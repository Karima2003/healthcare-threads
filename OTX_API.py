import os
import requests
import pandas as pd
import time
from datetime import datetime

API_KEY = os.environ.get("OTX_API_KEY") or "PUT_YOUR_KEY_HERE"
SEARCH_BASE = "https://otx.alienvault.com/api/v1/search/pulses"
TIMEOUT = 120
SLEEP = 2.0

if not API_KEY or API_KEY == "PUT_YOUR_KEY_HERE":
    raise SystemExit("❌ Définis OTX_API_KEY")

headers = {"X-OTX-API-KEY": API_KEY, "User-Agent": "otx-healthcare-search/1.0"}
session = requests.Session()
session.headers.update(headers)

print("🏥 RECHERCHE CIBLÉE: CYBERATTAQUES HEALTHCARE")
print("=" * 70)

# Termes de recherche pour healthcare
SEARCH_TERMS = [
    "healthcare",
    "hospital",
    "medical",
    "health sector",
    "clinic",
    "pharmaceutical",
    "patient data",
    "HIPAA",
    "medical device"
]

all_healthcare_pulses = []
seen_ids = set()

for term in SEARCH_TERMS:
    print(f"\n🔍 Recherche: '{term}'")
    print("-" * 60)
    
    page = 1
    max_pages = 20  # Limiter à 20 pages par terme
    
    while page <= max_pages:
        try:
            # URL de recherche
            search_url = f"{SEARCH_BASE}?q={term}&page={page}&limit=50"
            
            print(f"   Page {page}... ", end="", flush=True)
            r = session.get(search_url, timeout=TIMEOUT)
            r.raise_for_status()
            data = r.json()
            
            results = data.get("results", [])
            
            if not results:
                print("✓ (fin)")
                break
            
            # Ajouter les pulses uniques
            new_count = 0
            for pulse in results:
                pid = pulse.get("id")
                if pid and pid not in seen_ids:
                    seen_ids.add(pid)
                    all_healthcare_pulses.append(pulse)
                    new_count += 1
            
            print(f"✓ ({new_count} nouveaux, total: {len(all_healthcare_pulses)})")
            
            # Vérifier s'il y a une page suivante
            if not data.get("next"):
                break
            
            page += 1
            time.sleep(SLEEP)
            
        except requests.exceptions.HTTPError as e:
            if r.status_code == 429:
                print("⚠️  Rate limit, attente...")
                time.sleep(60)
                continue
            else:
                print(f"❌ Erreur {r.status_code}")
                break
        except Exception as e:
            print(f"❌ Erreur: {e}")
            break

print("\n" + "=" * 70)
print(f"✅ RECHERCHE TERMINÉE!")
print(f"🏥 Total attaques healthcare trouvées: {len(all_healthcare_pulses)}")

if all_healthcare_pulses:
    # Créer DataFrame
    df = pd.json_normalize(all_healthcare_pulses)
    
    # Ajouter colonnes de date
    if 'created' in df.columns:
        df['created_date'] = pd.to_datetime(df['created'], errors='coerce')
        df['year'] = df['created_date'].dt.year
        df['month'] = df['created_date'].dt.month
    
    # Trier par date (plus ancien en premier)
    if 'created_date' in df.columns:
        df = df.sort_values('created_date')
    
    # Sauvegarder
    filename = f"otx_healthcare_SEARCH_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    df.to_csv(filename, index=False, encoding="utf-8-sig")
    
    print(f"\n💾 Sauvegardé -> {filename}")
    
    if 'created_date' in df.columns:
        print(f"📅 Période couverte: {df['created_date'].min()} à {df['created_date'].max()}")
    
    # Statistiques par année
    if 'year' in df.columns:
        print(f"\n📊 DISTRIBUTION PAR ANNÉE:")
        year_counts = df['year'].value_counts().sort_index()
        for year, count in year_counts.items():
            if pd.notna(year):
                print(f"  {int(year)}: {count} attaques")
    
    # Top tags
    if 'tags' in df.columns:
        print(f"\n🏷️  TOP 15 TAGS:")
        all_tags = []
        for tags in df['tags']:
            if isinstance(tags, list):
                all_tags.extend(tags)
        if all_tags:
            tag_counts = pd.Series(all_tags).value_counts().head(15)
            for tag, count in tag_counts.items():
                print(f"  {tag}: {count}")
    
    # Top malware families
    if 'malware_families' in df.columns:
        print(f"\n🦠 TOP MALWARE:")
        all_malware = []
        for mf in df['malware_families']:
            if isinstance(mf, list):
                all_malware.extend(mf)
        if all_malware:
            mal_counts = pd.Series(all_malware).value_counts().head(10)
            for mal, count in mal_counts.items():
                print(f"  {mal}: {count}")
    
    # Top adversaires
    if 'adversary' in df.columns:
        print(f"\n👹 TOP ADVERSAIRES:")
        adv_counts = df['adversary'].value_counts().head(10)
        for adv, count in adv_counts.items():
            if pd.notna(adv) and str(adv).strip():
                print(f"  {adv}: {count} attaques")
    
    # Exemples d'attaques récentes
    print(f"\n📋 EXEMPLES D'ATTAQUES RÉCENTES:")
    recent = df.nlargest(5, 'created_date') if 'created_date' in df.columns else df.head(5)
    for idx, row in recent.iterrows():
        name = row.get('name', 'Unknown')[:70]
        date = str(row.get('created', 'Unknown'))[:10]
        tags = ', '.join(row.get('tags', [])[:3]) if isinstance(row.get('tags'), list) else ''
        print(f"\n  • {name}")
        print(f"    Date: {date} | Tags: {tags}")

else:
    print("\n❌ Aucune attaque healthcare trouvée.")
    print("💡 L'API search pourrait avoir des limitations.")
    print("💡 Essaie le script de debug pour voir la structure des données.")