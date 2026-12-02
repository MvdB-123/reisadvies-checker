"""Dagelijkse melding per mail versturen via Gmail (SMTP met een app-wachtwoord).

Alles uit omgevingsvariabelen (GitHub-geheimen), zodat er geen adressen in de openbare repo staan:
  MELDING_VAN            Gmail-adres van de afzender
  MELDING_AAN            ontvanger(s), komma-gescheiden (bv. het BZ-adres)
  GMAIL_APP_PASSWORD     app-wachtwoord van dat Gmail-account (Google-account > Beveiliging > App-wachtwoorden)
Ontbreekt er één, dan wordt er niets verstuurd (en zegt het logboek dat).
"""

from __future__ import annotations

import os
import smtplib
import sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import markdown

KLEUR = "#007bc7"


def html_mail(titel: str, md: str) -> str:
    md = "\n".join(r for r in md.split("\n") if not r.startswith("cc @"))
    inhoud = markdown.markdown(md)
    # Opmaak inline: mailprogramma's (Outlook) negeren veel stijlregels.
    inhoud = (inhoud.replace("<h2>", '<h2 style="font-size:18px;color:#154273;border-bottom:1px solid #e3e3e3;padding-bottom:4px;margin:22px 0 6px">')
              .replace("<h3>", '<h3 style="font-size:15px;color:#1a1a1a;margin:16px 0 4px">')
              .replace("<a ", f'<a style="color:{KLEUR}" ')
              .replace("<em>", '<em style="color:#5c5c5c">'))
    return f"""<!DOCTYPE html><html lang="nl"><body style="margin:0;padding:0;background:#ffffff">
<div style="font-family:'RO Sans','Segoe UI',Arial,sans-serif;font-size:14px;line-height:1.45;color:#1a1a1a;max-width:820px">
<div style="background:{KLEUR};color:#ffffff;padding:18px 22px"><div style="font-size:13px;opacity:.9">Reisadvies-checker</div>
<div style="font-size:22px;font-weight:700">{titel}</div></div>
<div style="padding:6px 22px 18px">{inhoud}</div></div></body></html>"""


def verstuur(uit: Path) -> int:
    van, aan, wachtwoord = (os.environ.get(k, "").strip() for k in ("MELDING_VAN", "MELDING_AAN", "GMAIL_APP_PASSWORD"))
    if not (van and aan and wachtwoord):
        print("Mail niet verstuurd: MELDING_VAN, MELDING_AAN of GMAIL_APP_PASSWORD ontbreekt.")
        return 0
    titel = (uit / "melding-titel.txt").read_text(encoding="utf-8").strip()
    md = (uit / "melding.md").read_text(encoding="utf-8")
    bericht = MIMEMultipart("alternative")
    bericht["Subject"] = titel
    bericht["From"] = f"Reisadvies-checker <{van}>"
    ontvangers = [a.strip() for a in aan.split(",") if a.strip()]
    bericht["To"] = ", ".join(ontvangers)
    bericht.attach(MIMEText(md, "plain", "utf-8"))
    bericht.attach(MIMEText(html_mail(titel, md), "html", "utf-8"))
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=60) as s:
        s.login(van, wachtwoord)
        s.sendmail(van, ontvangers, bericht.as_string())
    print(f"Mail verstuurd naar {len(ontvangers)} ontvanger(s).")
    return 0


if __name__ == "__main__":
    sys.exit(verstuur(Path(sys.argv[1] if len(sys.argv) > 1 else "site")))
