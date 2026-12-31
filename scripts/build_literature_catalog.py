#!/usr/bin/env python3
"""Build public/data/literature-catalog.json for the Marche edition.

Input: raw/curation/rows.json (curated decisions, 2026-11-20) and
raw/esummary_included.json (PubMed esummary for author initials and journal).
Only rows with decision == "include" enter the catalog.
Rows without a PMID (preprint) carry authors, journal and source_url on the row.
"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SCOPE = {"healthcare_amr": "healthcare_amr", "uso_antibiotici_umano": "human_antimicrobial_use",
         "stewardship": "antimicrobial_stewardship", "veterinaria_amr": "veterinary_amr",
         "animali_compagnia": "companion_animal_amr", "ambientale_amr": "environmental_amr", "fauna_selvatica": "wildlife_amr", "alimentare": "foodborne_amr"}
SCALE = {"struttura": "struttura nominata", "comune": "comune", "provincia": "provincia",
         "regione": "regione", "area_nominata": "area nominata"}
OPTIONAL = ("license", "publication_type", "peer_review_status", "version")
rows = json.load(open(ROOT / "raw/curation/rows.json"))
es = json.load(open(ROOT / "raw/esummary_included.json"))["result"]


def study_id(row):
    if row.get("id"):
        return row["id"]
    pmid = (row.get("pmid") or "").strip()
    if pmid:
        return f"pubmed_{pmid}"
    raise SystemExit("riga inclusa senza id né pmid")


records = []
for r in rows:
    if r["decision"] != "include":
        continue
    rid = study_id(r)
    pmid = (r.get("pmid") or "").strip() or None
    if pmid:
        s = es[pmid]
        authors = f"{s['sortfirstauthor']} et al." if len(s.get("authors", [])) > 1 else s["sortfirstauthor"]
        journal = s["source"]
        source_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
    else:
        authors = r["authors"]
        journal = r["journal"]
        source_url = r["source_url"]
    link = f"{r['place']}. Scala: {SCALE[r['scale']]}."
    if r.get("fulltext_check", "").startswith("Testo integrale"):
        link += " Luogo verificato sul testo integrale."
    # method_note: caveat pubblica (conteggi, non tassi). Non va nel place, perché
    # la parentesi finale di place diventa l'organismo del popup.
    note = (r.get("method_note") or "").strip()
    if note:
        if "%" in note:
            raise SystemExit(f"{rid}: method_note non può contenere percentuali")
        link += " " + note
    rec = {
        "id": rid, "year": int(r["year"]), "title": r["title"],
        "authors": authors, "journal": journal, "scope": SCOPE[r["sector"]],
        "geographic_link": link, "pmid": pmid, "doi": r["doi"] or None,
        "source_url": source_url}
    for key in OPTIONAL:
        if r.get(key):
            rec[key] = r[key]
    records.append(rec)
records.sort(key=lambda x: (-x["year"], x["id"]))
out = {"schema_version": "1.0", "edition": "marche_amr_atlas",
       "selection_note": ("Selezione curata il 2026-11-20 e aggiornata il 2026-12-31: studi regionali o locali con collegamento "
                          "territoriale esplicito alle Marche (titolo/abstract, o testo integrale open access per i casi "
                          "dubbi). L'afferenza degli autori da sola non basta. Esclusi per ora gli studi di sola "
                          "resistenza antifungina e ai biocidi (decisione di ambito aperta). Non equivale a una "
                          "revisione sistematica e gli studi locali non sono trasformati in stime regionali. "
                          "PMID 43106727 è inserito solo come conteggio di isolati: i tassi di resistenza del paper sono nazionali "
                          "(Italia vs Spagna); la provenienza regionale deriva dai metadati NCBI BioSample (geo_loc_name) citati "
                          "nella Data Availability; 14 isolati italiani non hanno regione dichiarata. "
                          "PMID 43177611 entra con risultati aggregati Umbria+Marche: il testo integrale non separa i numeri "
                          "tra le due regioni e non si derivano tassi regionali delle Marche. "
                          "rs-12160603 è un preprint Research Square (versione 1, 2026-12-30), non sottoposto a revisione "
                          "paritaria: resta etichettato come preprint. Nessun PMID assegnato. Licenza CC BY 4.0."),
       "records": records}
(ROOT / "public/data/literature-catalog.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(len(records))
