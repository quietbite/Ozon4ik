"""
Полное обучение проекта одной командой (из корня проекта):
    python models_study/train_all.py
Порядок: рекомендации -> поиск -> модель цен -> снимок демо-товаров.
Пропустить шаги:  python models_study/train_all.py --skip recommender search
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent   # корень проекта (там лежит data/)
STUDY = ROOT / "models_study"

# (имя шага, скрипт или модуль, режим запуска, входные файлы, файлы-результаты)
# режим "file": python models_study/<скрипт>; режим "module": python -m <модуль>
STEPS = [
    ("recommender", "recommender_train.py", "file",
     ["data/raw/events.csv"],
     ["models/bundle.joblib"]),
    ("search", "models_study.search_train", "module",
     ["data/raw/olist_products_dataset.csv",
      "data/raw/product_category_name_translation.csv"],
     ["models/search_bundle.joblib"]),
    ("pricing", "pricing_train.py", "file",
     ["data/processed/pricing_weekly.parquet"],
     ["models/pricing_bundle.joblib", "data/processed/pricing_test.parquet"]),
    ("snapshot", "pricing_snapshot.py", "file",
     ["data/processed/pricing_weekly.parquet", "models/pricing_bundle.joblib"],
     ["data/processed/pricing_demo.parquet"]),
]

# шаги, которые нужно пропустить (список после --skip)
skip = set()
if "--skip" in sys.argv:
    skip = set(sys.argv[sys.argv.index("--skip") + 1:])

for name, script, mode, needs, makes in STEPS:
    if name in skip:
        print(f"\n=== {name}: пропущен ===")
        continue

    # проверяем, что входные файлы на месте
    missing = [f for f in needs if not (ROOT / f).exists()]
    if missing:
        sys.exit(f"[{name}] нет входных файлов: {missing}")

    print(f"\n=== {name}: {script} ===")
    t0 = time.time()
    cmd = ([sys.executable, "-m", script] if mode == "module"
           else [sys.executable, str(STUDY / script)])
    # cwd=ROOT: скрипты используют относительные пути data/..., models/...
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode != 0:
        sys.exit(f"[{name}] скрипт завершился с ошибкой (код {result.returncode}), дальше не идём")

    # проверяем, что результаты созданы
    not_made = [f for f in makes if not (ROOT / f).exists()]
    if not_made:
        sys.exit(f"[{name}] скрипт отработал, но не создал: {not_made}")
    print(f"=== {name}: готово за {time.time() - t0:.0f} с ===")

print("\nВсё обучено. Проверки слоёв:")
print("  python models/check_recommender.py")
print("  python models/check_pricing.py")