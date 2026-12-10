import asyncio
import os

import discord
from discord import app_commands
from dotenv import load_dotenv

import legion_test

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
STAFF_ROLE_NAME = "Void Staff"
MEMBER_ROLE_NAME = "Member"
MEMBER_ROLE_ALIASES = {"member", "membru", "membri", "members"}
STAFF_ROLE_ALIASES = {"void staff"}
# Cine are unul din aceste grade primeste automat Void staff + Member
SOURCE_RANKS = {"pc checker", "anticheater", "anticheater principal"}


def log(*args):
    print(*args, flush=True)  # flush ca sa apara imediat in logurile Render


def find_role(guild: discord.Guild, names: set) -> discord.Role | None:
    """Rolul cu numele in `names` (litere mari/mici ignorate); daca sunt mai multe, cel cu cei mai multi membri."""
    matches = [r for r in guild.roles if r.name.strip().lower() in names]
    return max(matches, key=lambda r: len(r.members)) if matches else None

intents = discord.Intents.default()
intents.members = True  # activeaza "Server Members Intent" in Developer Portal


async def keepalive():
    """Se viziteaza singur la fiecare 10 minute ca Render (plan gratuit) sa nu adoarma."""
    import aiohttp

    url = os.getenv("RENDER_EXTERNAL_URL")
    if not url:
        return
    async with aiohttp.ClientSession() as session:
        while True:
            await asyncio.sleep(600)
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as r:
                    log(f"keepalive {r.status}")
            except Exception as e:
                log(f"keepalive eroare: {e}")


class OwnerOnlyTree(app_commands.CommandTree):
    """Doar owner-ul serverului poate folosi comenzile botului."""

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.guild and interaction.user.id == interaction.guild.owner_id:
            return True
        await interaction.response.send_message(
            "Doar owner-ul serverului poate folosi botul.", ephemeral=True)
        return False


class Bot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = OwnerOnlyTree(self)

    async def setup_hook(self):
        await self.tree.sync()
        # serverul web (site-ul de sanctiuni + testul LEGION); pe VPS fara PORT porneste pe 8080
        port = os.getenv("PORT") or "8080"
        if port:
            from aiohttp import web

            async def health(_):
                return web.Response(text="mrn pcchecker void online")

            app = web.Application()
            site = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
            if os.path.isdir(site):
                # site-ul de sanctiuni (informativ) la adresa principala
                async def index(_):
                    return web.FileResponse(os.path.join(site, "index.html"))

                app.router.add_get("/", index)
                app.router.add_get("/health", health)
                legion_test.setup(app, self, site)  # testul LEGION la /legion
                app.router.add_static("/", site, show_index=False)
            else:
                app.router.add_get("/", health)
            runner = web.AppRunner(app)
            await runner.setup()
            await web.TCPSite(runner, "0.0.0.0", int(port)).start()
            asyncio.create_task(keepalive())


bot = Bot()


async def ensure_staff_role(guild: discord.Guild) -> discord.Role | None:
    """Gaseste sau creeaza automat rolul Void Staff."""
    role = find_role(guild, STAFF_ROLE_ALIASES)
    if role:
        return role
    try:
        return await guild.create_role(
            name=STAFF_ROLE_NAME,
            colour=discord.Colour.purple(),
            hoist=True,
            permissions=discord.Permissions(
                kick_members=True, ban_members=True, manage_messages=True,
                moderate_members=True, view_audit_log=True,
            ),
            reason="Creat automat de bot",
        )
    except discord.Forbidden:
        log(f"[{guild.name}] Nu pot crea rolul (lipseste Manage Roles).")
        return None


def is_staff(interaction: discord.Interaction) -> bool:
    m = interaction.user
    if m.guild_permissions.administrator:
        return True
    return any(r.name.strip().lower() in (STAFF_ROLE_ALIASES | SOURCE_RANKS) for r in m.roles)


def staff_only():
    async def predicate(interaction: discord.Interaction) -> bool:
        if is_staff(interaction):
            return True
        raise app_commands.CheckFailure("Doar Void Staff poate folosi comanda asta.")
    return app_commands.check(predicate)


@bot.event
async def on_ready():
    log(f"Botul este online ca {bot.user} (id {bot.user.id})")
    await bot.change_presence(activity=discord.Game("mrn pcchecker void | /help"))
    log(f"Servere: {[(g.name, g.member_count, len(g.members)) for g in bot.guilds]}")
    for guild in bot.guilds:
        await ensure_staff_role(guild)
        await ensure_member_role(guild)
        counts: dict = {}
        for m in guild.members:
            res = await sync_ranks(m)
            counts[res] = counts.get(res, 0) + 1
        log(f"[{guild.name}] sync: {counts} | bot top role: {guild.me.top_role.name}")


@bot.event
async def on_guild_join(guild: discord.Guild):
    await ensure_staff_role(guild)
    await ensure_member_role(guild)


async def ensure_member_role(guild: discord.Guild) -> discord.Role | None:
    """Gaseste rolul Member/Membru existent (orice litere) sau il creeaza."""
    role = find_role(guild, MEMBER_ROLE_ALIASES)
    if role:
        return role
    try:
        return await guild.create_role(name=MEMBER_ROLE_NAME, reason="Creat automat de bot")
    except discord.Forbidden:
        log(f"[{guild.name}] Nu pot crea rolul Member (lipseste Manage Roles).")
        return None


async def sync_ranks(member: discord.Member) -> str:
    """Toti membrii primesc Member; cine are Pc checker/Anticheater/Anticheater Principal primeste si Void staff."""
    if member.bot:
        return "bot"
    names = {r.name.strip().lower() for r in member.roles}
    wanted = [await ensure_member_role(member.guild)]
    if names & SOURCE_RANKS:
        wanted.insert(0, await ensure_staff_role(member.guild))
    if not all(wanted):
        return "nu pot crea/gasi rolurile"
    missing = [r for r in wanted if r not in member.roles]
    if not missing:
        return "le are deja"
    try:
        await member.add_roles(*missing, reason="Grade automate")
        log(f"[{member.guild.name}] {member}: adaugat {[r.name for r in missing]}")
        await asyncio.sleep(0.5)  # evita rate limit
        return "adaugat"
    except discord.Forbidden:
        log(f"[{member.guild.name}] FORBIDDEN pentru {member}: rolul botului trebuie sa fie deasupra rolurilor.")
        return "blocat (rolul botului prea jos sau lipseste Manage Roles)"
    except discord.HTTPException as e:
        log(f"[{member.guild.name}] eroare {e.status} pentru {member}: {e}")
        return f"eroare {e.status}"


@bot.tree.command(name="sync", description="Da gradele automate tuturor acum (doar admin)")
@app_commands.guild_only()
@app_commands.checks.has_permissions(administrator=True)
async def sync_cmd(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    guild = interaction.guild
    if len(guild.members) < guild.member_count:
        await guild.chunk()
    counts: dict = {}
    for m in guild.members:
        res = await sync_ranks(m)
        counts[res] = counts.get(res, 0) + 1
    staff_role = find_role(guild, STAFF_ROLE_ALIASES)
    member_role = find_role(guild, MEMBER_ROLE_ALIASES)
    lines = [f"- {k}: {v}" for k, v in counts.items()]
    await interaction.followup.send(
        f"Membri vazuti: {len(guild.members)} din {guild.member_count}\n"
        f"Rol staff: {staff_role.name if staff_role else 'LIPSA'} | Rol member: {member_role.name if member_role else 'LIPSA'}\n"
        f"Rolul botului: {guild.me.top_role.name} (pozitia {guild.me.top_role.position})\n"
        + "\n".join(lines),
        ephemeral=True,
    )


@bot.event
async def on_member_update(before: discord.Member, after: discord.Member):
    if before.roles != after.roles:
        await sync_ranks(after)


@bot.event
async def on_member_join(member: discord.Member):
    if not member.bot:
        role = await ensure_member_role(member.guild)
        if role:
            try:
                await member.add_roles(role, reason="Auto-role la intrare")
            except discord.Forbidden:
                log(f"[{member.guild.name}] Rolul botului trebuie sa fie deasupra lui {MEMBER_ROLE_NAME}.")
    channel = member.guild.system_channel
    if channel:
        await channel.send(f"Bine ai venit pe server, {member.mention}! 🎉")


@bot.tree.error
async def on_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    msg = str(error) if isinstance(error, app_commands.CheckFailure) else "A aparut o eroare."
    if not isinstance(error, app_commands.CheckFailure):
        log(error)
    if interaction.response.is_done():
        await interaction.followup.send(msg, ephemeral=True)
    else:
        await interaction.response.send_message(msg, ephemeral=True)


def can_act(interaction: discord.Interaction, target: discord.Member) -> str | None:
    """Returneaza un mesaj de eroare daca actiunea nu e permisa, altfel None."""
    if target == interaction.user:
        return "Nu poti face asta asupra ta."
    if target == interaction.guild.me:
        return "Nu pot face asta asupra mea."
    if target.id == interaction.guild.owner_id:
        return "Nu poti face asta asupra owner-ului."
    if interaction.user.id != interaction.guild.owner_id and target.top_role >= interaction.user.top_role:
        return "Rolul tau nu e mai mare decat al lui."
    if target.top_role >= interaction.guild.me.top_role:
        return "Rolul botului trebuie sa fie mai sus decat al lui (muta rolul botului in sus)."
    return None


@bot.tree.command(name="ban", description="Baneaza un membru")
@app_commands.describe(member="Cine", reason="Motiv")
@app_commands.guild_only()
@staff_only()
async def ban(interaction: discord.Interaction, member: discord.Member, reason: str = "Fara motiv"):
    err = can_act(interaction, member)
    if err:
        return await interaction.response.send_message(err, ephemeral=True)
    await member.ban(reason=f"{interaction.user}: {reason}", delete_message_days=0)
    await interaction.response.send_message(f"🔨 {member} a fost banat. Motiv: {reason}")


@bot.tree.command(name="kick", description="Da kick unui membru")
@app_commands.describe(member="Cine", reason="Motiv")
@app_commands.guild_only()
@staff_only()
async def kick(interaction: discord.Interaction, member: discord.Member, reason: str = "Fara motiv"):
    err = can_act(interaction, member)
    if err:
        return await interaction.response.send_message(err, ephemeral=True)
    await member.kick(reason=f"{interaction.user}: {reason}")
    await interaction.response.send_message(f"👢 {member} a primit kick. Motiv: {reason}")


@bot.tree.command(name="clear", description="Sterge ultimele N mesaje")
@app_commands.describe(amount="Cate mesaje (1-100)")
@app_commands.guild_only()
@staff_only()
async def clear(interaction: discord.Interaction, amount: app_commands.Range[int, 1, 100]):
    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=amount)
    await interaction.followup.send(f"Am sters {len(deleted)} mesaje.", ephemeral=True)


@bot.tree.command(name="staff", description="Da sau scoate gradul Void Staff (doar admin)")
@app_commands.describe(member="Cine", action="add sau remove")
@app_commands.choices(action=[
    app_commands.Choice(name="add", value="add"),
    app_commands.Choice(name="remove", value="remove"),
])
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.checks.has_permissions(administrator=True)
async def staff(interaction: discord.Interaction, member: discord.Member, action: app_commands.Choice[str]):
    role = await ensure_staff_role(interaction.guild)
    if not role:
        return await interaction.response.send_message(
            "Nu pot crea/gasi rolul. Da-mi permisiunea Manage Roles.", ephemeral=True)
    if role >= interaction.guild.me.top_role:
        return await interaction.response.send_message(
            "Muta rolul botului deasupra lui Void Staff.", ephemeral=True)
    if action.value == "add":
        await member.add_roles(role, reason=f"Dat de {interaction.user}")
        await interaction.response.send_message(f"✅ {member.mention} este acum **{STAFF_ROLE_NAME}**.")
    else:
        await member.remove_roles(role, reason=f"Scos de {interaction.user}")
        await interaction.response.send_message(f"❌ {member.mention} nu mai este **{STAFF_ROLE_NAME}**.")


@bot.tree.command(name="ping", description="Verifica latenta botului")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message(f"Pong! {round(bot.latency * 1000)} ms")


@bot.tree.command(name="help", description="Lista de comenzi")
async def help_cmd(interaction: discord.Interaction):
    await interaction.response.send_message(
        "**Doar owner-ul serverului:** /ban, /kick, /clear, /staff add|remove, /sync, /ping, /help",
        ephemeral=True,
    )


if not TOKEN:
    raise SystemExit("Lipseste DISCORD_TOKEN. Copiaza .env.example in .env si pune tokenul.")

bot.run(TOKEN)
