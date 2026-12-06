// ============================================================
//  SANCȚIUNI — VOID ROMANIA (doar informativ)
//  Format: [categorie, faptă, cuvinte-cheie, sancțiune jucător, sancțiune staff]
//  !!! Duratele (jail/ban) sunt ORIENTATIVE — pe site-ul de regulament
//  nu sunt afișate. Modifică-le aici după regulile voastre reale.
//  Excepții luate din regulament: Low Effort RP = ban 7 zile,
//  suferințe la jaf = jail 200 CP.
// ============================================================
const W = "Nivel II — Warn Staff";            // staff, abatere obișnuită
const R = "Nivel IV — Remove / Blacklist";    // staff, abatere gravă

window.DATE = [
  ["Roleplay", "Disconnect în Roleplay", "dc disconnect", "Jail 60 min", W],
  ["Roleplay", "Fail-RP", "failrp fail rp", "Jail 30 min", W],
  ["Roleplay", "No-Fear", "nofear fear rp", "Jail 30 min", W],
  ["Roleplay", "PowerGaming (PG)", "powergaming power gaming pg", "Jail 60 min", W],
  ["Roleplay", "Refuz Roleplay", "refuz rp", "Jail 60 min", W],
  ["Roleplay", "Roleplay Dezgustător", "dezgustator", "Jail 90 min", W],
  ["Roleplay", "Suferințe (RP forțat / exagerat)", "suferinte suferinta", "Jail 200 CP", W],
  ["Roleplay", "RP cu acțiune teroristă", "terorist terorism", "Jail 120 min", W],
  ["Roleplay", "Bombardier", "bombardier harțuire", "Jail 90 min", W],
  ["Roleplay", "Low Effort Roleplay", "low effort", "Ban 7 zile", W],
  ["Roleplay", "Jefuit înainte de orele necesare", "jefuit ore", "Jail 60 min", W],
  ["Chat & OOC", "Metagaming (MG)", "metagaming mg", "Jail 60 min", "Nivel III — Suspendare / Degradare"],
  ["Chat & OOC", "Mixing (IC cu OOC)", "mixing", "Jail 30 min + mute", W],
  ["Chat & OOC", "Free-Chat", "freechat free chat", "Mute 60 min", W],
  ["Chat & OOC", "OOC în IC", "ooc", "Jail 30 min", W],
  ["Chat & OOC", "Culori / nume indecente în chat", "culori nume indecente", "Kick", W],
  ["Vehicule", "Condus Non-RP", "non rp driving condus", "Jail 30 min", W],
  ["Vehicule", "Haotic Drive", "haotic", "Jail 30 min", W],
  ["Vehicule", "Car Ram", "ram", "Jail 45 min", W],
  ["Vehicule", "Car Surf", "surf", "Jail 30 min", W],
  ["Vehicule", "Chicken Run", "chicken", "Jail 30 min", W],
  ["Vehicule", "Olympic Swim", "olympic swim inot", "Jail 30 min", W],
  ["Combat", "RDM — ucidere fără motiv", "rdm random deathmatch", "Jail 120 min", W],
  ["Combat", "VDM — ucidere cu vehiculul", "vdm vehicle deathmatch", "Jail 120 min", W],
  ["Combat", "DeathMatch", "dm deathmatch", "Jail 120 min", W],
  ["Combat", "Heli DM", "heli", "Jail 120 min", W],
  ["Combat", "Revenge Kill", "revenge", "Jail 90 min", W],
  ["Combat", "Rob & Kill", "rob kill", "Jail 120 min", W],
  ["Arme", "Armă fără motiv", "arma", "Jail 60 min", W],
  ["Arme", "Armă în zonă publică", "arma zona publica", "Jail 60 min", W],
  ["Arme", "Regulament port armă (SNS)", "sns port arma permis", "Jail 60 min", W],
  ["Arme", "Activități ilegale în afara orelor", "ilegal ore", "Jail 60 min", W],
  ["Poliție", "Cop Bait", "copbait bait", "Jail 60 min", W],
  ["Poliție", "Cop Fear", "copfear", "Jail 60 min", W],
  ["Poliție", "Fake Cop", "fakecop", "Jail 90 min", W],
  ["Poliție", "Fugă de poliție (banal)", "fuga politie", "Jail 30 min", W],
  ["Poliție", "DC în RP cu Poliția", "dc politie combat logging", "Jail 120 min", W],
  ["Poliție", "Trimis la jail cu cătușe", "catuse", "Jail 60 min", W],
  ["Poliție", "T&C Facțiune (<14 zile)", "tc factiune", "Jail 60 min", W],
  ["Tickete", "Spam tickete", "spam ticket", "Mute / Jail 30 min", W],
  ["Tickete", "Ticket în RP", "ticket rp", "Jail 30 min", W],
  ["Tickete", "Ticket aiurea", "ticket aiurea", "Jail 30 min", W],
  ["Tickete", "Minciuni la ticket", "minciuni ticket", "Ban 1 zi", "Nivel III — Suspendare / Degradare"],
  ["Tickete", "Miștouri la ticket", "mistouri ticket", "Jail 30 min", W],
  ["Tickete", "Disconnect la ticket", "dc ticket", "Jail 60 min", W],
  ["Tickete", "Injurii în ticket", "injurii ticket", "Ban 1 zi", "Nivel III — Suspendare / Degradare"],
  ["Abuzuri", "Bug Abuse", "bug abuse bug", "Ban 7 zile", R],
  ["Abuzuri", "Bug Abuse la jail", "bug jail", "Ban 7 zile", R],
  ["Abuzuri", "Stream Snipe", "stream snipe", "Ban 3 zile", W],
  ["Abuzuri", "Scam", "scam inselaciune", "Ban 7 zile", R],
  ["Abuzuri", "Corupție", "coruptie", "Ban 7 zile", R],
  ["Abuzuri", "Hack", "hack cheat", "Ban permanent", R]
];

window.NIVELE_STAFF = [
  ["I", "Avertisment verbal"], ["II", "Warn Staff"],
  ["III", "Suspendare / Degradare"], ["IV", "Remove / Blacklist"]
];
