"""Testul de admitere LEGION, gazduit pe serverul web al botului.

Pagina: /legion  (fisierul site/legion.html)
API:    POST /api/legion/start   {name, sid}          -> intrebarile, fara raspunsuri
        POST /api/legion/answer  {token, idx, choice} -> urmatoarea intrebare sau rezultatul

Corectarea se face doar aici, pe server, deci baremul nu ajunge in browserul candidatului.
Rezultatul se trimite pe Discord in canalul din variabila LEGION_CHANNEL_ID
si se salveaza si in legion_results.jsonl.
"""
import asyncio
import json
import os
import re
import secrets
import time

import discord
from aiohttp import web

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS_FILE = os.path.join(HERE, "legion_results.jsonl")
MAX_WRONG = 3
SESSION_TTL = 30 * 60  # un test neterminat expira dupa 30 de minute
PASS_COLOR = discord.Colour(0x5EE0A0)
FAIL_COLOR = discord.Colour(0xFF6B81)
OPEN_COLOR = discord.Colour(0xA49CC4)

# (intrebare, [A, B, C, D], index raspuns corect: 0 = A ... 3 = D)
PARTS = [
    ("Subiectul 1 · Regulament LEGION", [
        ("Cu ce se ocupă organizația LEGION?",
         ["Protecția Sindicatului și prinderea jefuitorilor", "Organizarea curselor ilegale",
          "Administrarea afacerilor", "Organizarea evenimentelor"], 0),
        ("Care este principala responsabilitate a unui membru LEGION?",
         ["Să provoace conflicte", "Să protejeze membrii Sindicatului",
          "Să urmărească interese personale", "Să ignore ordinele conducerii"], 1),
        ("Ce trebuie să faci dacă un membru al Sindicatului este atacat?",
         ["Să ignori situația", "Să abandonezi zona",
          "Să anunți echipa și să intervii conform regulamentului", "Să pleci fără să anunți"], 2),
        ("Care este scopul patrulării LEGION?",
         ["Supravegherea zonelor importante și identificarea persoanelor suspecte", "Organizarea curselor",
          "Distracția membrilor", "Căutarea vehiculelor de vânzare"], 0),
        ("Ce trebuie să faci când identifici un jefuitor?",
         ["Să îl ajuți să fugă", "Să îl ignori",
          "Să gestionezi situația conform regulamentului și procedurilor RP", "Să părăsești zona"], 2),
        ("Care este rolul escortei organizate de LEGION?",
         ["Protejarea membrilor Sindicatului în timpul deplasărilor", "Organizarea întâlnirilor",
          "Participarea la curse", "Controlul afacerilor"], 0),
        ("Ce trebuie să faci dacă primești informații despre un posibil atac asupra Sindicatului?",
         ["Să răspândești informația tuturor", "Să verifici informația și să anunți superiorii",
          "Să ignori informația", "Să acționezi fără să comunici cu echipa"], 1),
        ("Ce trebuie să conțină un raport după o intervenție?",
         ["Doar numele membrilor", "Descrierea situației, persoanele implicate și rezultatul intervenției",
          "Doar părerea personală", "Informații neverificate"], 1),
        ("Cum trebuie să se comporte un membru LEGION în timpul unei misiuni?",
         ["Să acționeze individual", "Să provoace conflicte",
          "Să respecte disciplina, echipa și ordinele regulamentare", "Să ignore superiorii"], 2),
        ("Ce calități trebuie să aibă un membru LEGION?",
         ["Seriozitate, disciplină și responsabilitate", "Impulsivitate și lipsă de respect",
          "Interes personal și indisciplină", "Dorința de a provoca conflicte"], 0),
    ]),
    ("Subiectul 2 · Regulament OOC", [
        ("Ce înseamnă No Fear RP?",
         ["Să nu respecți ordinele superiorilor", "Să nu îți fie frică pentru viața personajului în situații periculoase",
          "Să folosești informații din afara jocului", "Să părăsești serverul în timpul unei acțiuni"], 1),
        ("Ce reprezintă PowerGaming?",
         ["Folosirea unor acțiuni nerealiste sau impunerea unui rezultat fără posibilitatea de reacție a celuilalt",
          "Folosirea unui vehicul personal", "Comunicarea prin stație", "Respectarea regulamentului"], 0),
        ("Cum se numește folosirea informațiilor aflate pe Discord pentru a acționa în joc?",
         ["Fail RP", "MetaGaming", "No Fear", "Cop Baiting"], 1),
        ("Ce reprezintă Fail RP?",
         ["Respectarea scenariului RP", "Comportamentul care încalcă realismul și desfășurarea normală a Roleplay-ului",
          "Participarea la o acțiune legală", "Comunicarea cu un coleg"], 1),
        ("Ce înseamnă Combat Log?",
         ["Ieșirea intenționată de pe server pentru a evita o situație RP", "Schimbarea hainelor personajului",
          "Folosirea stației radio", "Intrarea într-un magazin"], 0),
    ]),
]
# lista plata: (index subiect, intrebare, variante, corect)
QUESTIONS = [(pi, q, o, c) for pi, (_, qs) in enumerate(PARTS) for (q, o, c) in qs]
PUBLIC_QUESTIONS = [{"part": pi, "q": q, "o": o} for pi, q, o, _ in QUESTIONS]
PUBLIC_PARTS = [{"name": name, "count": len(qs)} for name, qs in PARTS]

sessions: dict[str, dict] = {}


def log(*args):
    print(*args, flush=True)


def _bad(msg: str, status: int = 400):
    return web.json_response({"error": msg}, status=status)


async def _read_json(request: web.Request) -> dict:
    try:
        data = await request.json()
        return data if isinstance(data, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return {}


def _result(s: dict, status: str, note: str = "") -> dict:
    return {
        "status": status, "name": s["name"], "sid": s["sid"],
        "s1": s["score"][0], "s1_total": PUBLIC_PARTS[0]["count"],
        "s2": s["score"][1], "s2_total": PUBLIC_PARTS[1]["count"],
        "wrong": s["wrong"], "max_wrong": MAX_WRONG,
        "answered": s["idx"], "total": len(QUESTIONS),
        "note": note, "time": int(time.time()),
    }


def _embed(r: dict) -> discord.Embed:
    colour = {"ADMIS": PASS_COLOR, "PICAT": FAIL_COLOR}.get(r["status"], OPEN_COLOR)
    icon = {"ADMIS": "✅", "PICAT": "❌"}.get(r["status"], "⏳")
    e = discord.Embed(title=f"{icon} Test admitere LEGION · {r['status']}", colour=colour)
    e.add_field(name="Nume IC", value=discord.utils.escape_markdown(r["name"]), inline=True)
    e.add_field(name="ID server", value=r["sid"], inline=True)
    e.add_field(name="Greșeli", value=f"{r['wrong']} / {r['max_wrong']}", inline=True)
    e.add_field(name="Subiectul 1 · LEGION", value=f"{r['s1']} / {r['s1_total']}", inline=True)
    e.add_field(name="Subiectul 2 · OOC", value=f"{r['s2']} / {r['s2_total']}", inline=True)
    e.add_field(name="Întrebări parcurse", value=f"{r['answered']} / {r['total']}", inline=True)
    if r["note"]:
        e.add_field(name="Observație", value=r["note"], inline=False)
    e.set_footer(text="Void Romania · LEGION")
    e.timestamp = discord.utils.utcnow()
    return e


async def _publish(bot: discord.Client, r: dict):
    """Salveaza rezultatul in fisier si il trimite in canalul de rezultate."""
    try:
        with open(RESULTS_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    except OSError as e:
        log(f"[legion] nu pot scrie {RESULTS_FILE}: {e}")
    log(f"[legion] {r['name']} (ID {r['sid']}): {r['status']} | greseli {r['wrong']}")

    channel_id = os.getenv("LEGION_CHANNEL_ID", "").strip()
    if not channel_id.isdigit():
        log("[legion] LEGION_CHANNEL_ID nu e setat; rezultatul nu a fost trimis pe Discord.")
        return
    try:
        await bot.wait_until_ready()
        channel = bot.get_channel(int(channel_id)) or await bot.fetch_channel(int(channel_id))
        await channel.send(embed=_embed(r), allowed_mentions=discord.AllowedMentions.none())
    except (discord.HTTPException, discord.InvalidData) as e:
        log(f"[legion] nu pot trimite in canalul {channel_id}: {e}")


def setup(app: web.Application, bot: discord.Client, site_dir: str):
    """Adauga pagina si API-ul testului pe serverul web al botului."""
    page = os.path.join(site_dir, "legion.html")

    async def legion_page(_):
        return web.FileResponse(page)

    async def start(request: web.Request):
        data = await _read_json(request)
        name = " ".join(str(data.get("name", "")).split())[:40]
        sid = str(data.get("sid", "")).strip()
        if len(name) < 3 or " " not in name or not re.fullmatch(r"[^\x00-\x1f<>@`]+", name):
            return _bad("Scrie numele complet al personajului (prenume și nume).")
        if not re.fullmatch(r"\d{1,8}", sid):
            return _bad("ID-ul trebuie să conțină doar cifre.")
        if len(sessions) > 500:
            return _bad("Prea multe teste deschise acum. Încearcă din nou peste câteva minute.", 503)
        token = secrets.token_urlsafe(18)
        sessions[token] = {"name": name, "sid": sid, "idx": 0, "wrong": 0, "score": [0, 0],
                           "seen": time.time()}
        return web.json_response({"token": token, "parts": PUBLIC_PARTS,
                                  "questions": PUBLIC_QUESTIONS, "max_wrong": MAX_WRONG})

    async def answer(request: web.Request):
        data = await _read_json(request)
        s = sessions.get(str(data.get("token", "")))
        if not s:
            return _bad("Testul a expirat sau nu există. Reîncarcă pagina.", 404)
        idx, choice = data.get("idx"), data.get("choice")
        if idx != s["idx"]:
            # dublu-click sau cerere veche: trimitem starea curenta, fara sa notam de doua ori
            return web.json_response({"done": False, "idx": s["idx"], "wrong": s["wrong"]})
        if not isinstance(choice, int) or not 0 <= choice <= 3:
            return _bad("Răspuns invalid.")
        pi, _, _, correct = QUESTIONS[s["idx"]]
        if choice == correct:
            s["score"][pi] += 1
        else:
            s["wrong"] += 1
        s["idx"] += 1
        s["seen"] = time.time()
        if s["wrong"] >= MAX_WRONG or s["idx"] >= len(QUESTIONS):
            sessions.pop(data["token"], None)
            if s["wrong"] >= MAX_WRONG:
                note = (f"Testul s-a oprit la {MAX_WRONG} răspunsuri greșite."
                        if s["idx"] < len(QUESTIONS) else "")
                r = _result(s, "PICAT", note)
            else:
                r = _result(s, "ADMIS")
            asyncio.create_task(_publish(bot, r))
            return web.json_response({"done": True, "result": r})
        return web.json_response({"done": False, "idx": s["idx"], "wrong": s["wrong"]})

    async def cleanup():
        while True:
            await asyncio.sleep(60)
            now = time.time()
            for token, s in list(sessions.items()):
                if now - s["seen"] > SESSION_TTL:
                    sessions.pop(token, None)
                    await _publish(bot, _result(s, "NETERMINAT",
                                                "Candidatul a început testul, dar nu l-a terminat."))

    app.router.add_get("/legion", legion_page)
    app.router.add_post("/api/legion/start", start)
    app.router.add_post("/api/legion/answer", answer)
    asyncio.create_task(cleanup())
