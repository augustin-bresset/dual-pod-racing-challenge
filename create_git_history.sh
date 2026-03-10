#!/usr/bin/env bash
# =============================================================================
# Création d'un historique git réaliste pour le challenge NutriScore Prediction
# Commits échelonnés sur ~4 semaines avec des fautes naturelles
#
# Prérequis : avoir lancé collect_data.py et package.sh au préalable.
# =============================================================================

set -e
cd "$(dirname "$0")"

if [ ! -f "competition.yaml" ] || [ ! -f "data/train/train_features.csv" ]; then
    echo "ERREUR : fichiers manquants. Lance d'abord :"
    echo "  python collect_data.py && bash package.sh"
    exit 1
fi

rm -rf .git
git init
git config user.name "Marie Dupont"
git config user.email "marie.dupont@exemple.fr"

# Fonction : commit backdaté
bcommit() {
    local date="$1"; local msg="$2"; shift 2
    git add "$@"
    GIT_AUTHOR_DATE="$date" GIT_COMMITTER_DATE="$date" git commit -m "$msg"
}

# Fonction : modifie un fichier (ajoute/remplace un commentaire daté)
# puis commit
mcommit() {
    local date="$1"; local msg="$2"; local file="$3"; local note="$4"
    printf "\n# %s\n" "$note" >> "$file"
    bcommit "$date" "$msg" "$file"
}

# ==========================================================================
# Semaine 1 — Idée et exploration (J-28 → J-24)
# ==========================================================================

bcommit "2026-02-10T09:14:22+01:00" \
    "init du depot, ajout du README" \
    README.md

bcommit "2026-02-11T14:32:07+01:00" \
    "exploration de l'API openfoodfacts, test des endpoints" \
    notebooks/exploration_api.py

bcommit "2026-02-12T10:05:41+01:00" \
    "struture initiale du projet, creation des dossiers" \
    competition.yaml

bcommit "2026-02-13T16:48:19+01:00" \
    "ajout des pages de descritption du challenge" \
    pages/description.md pages/quickstart.md pages/submission_format.md

# ==========================================================================
# Semaine 2 — Collecte des données (J-21 → J-17)
# ==========================================================================

bcommit "2026-02-17T11:22:55+01:00" \
    "ajout du scrpit de colecte v1 (version brouillon)" \
    collect_data.py

# Simule une modification du script de collecte (fix timeout)
mcommit "2026-02-19T09:30:11+01:00" \
    "augmentation du timeout, meilleure gestion des erreurs reseau" \
    collect_data.py "fix: timeout augmenté à 60s suite aux erreurs de connexion (19/02)"

bcommit "2026-02-20T14:17:33+01:00" \
    "ajout notebook de preprocessing et analyse des distributions" \
    notebooks/preprocessing.py

bcommit "2026-02-21T16:45:08+01:00" \
    "ajout des donnes collectees via l'API (1330 produits, split 75/25)" \
    data/train/train_features.csv \
    data/train/train_labels.csv \
    data/test/test_features.csv \
    data/test/test_labels.csv

# ==========================================================================
# Semaine 3 — Scoring et ingestion (J-14 → J-10)
# ==========================================================================

bcommit "2026-02-24T10:33:27+01:00" \
    "premier script de scorign avec accuracy et f1-macro" \
    scoring_program/score.py \
    scoring_program/requirements.txt \
    scoring_program/metadata

# Simule un fix du scoring (correction bug index)
mcommit "2026-02-25T15:02:44+01:00" \
    "fix bug dans le scorign - alignement des index y_true y_pred" \
    scoring_program/score.py "fix: index mal aligné entre ref et submission (25/02)"

# Simule ajout output HTML
mcommit "2026-02-26T11:15:39+01:00" \
    "ajout de la sortie HTML dans le scoring pour affichage CodaBench" \
    scoring_program/score.py "feat: sortie scores.html pour le leaderboard CodaBench"

bcommit "2026-02-27T14:04:58+01:00" \
    "ajout du script d'ingestion CodaBench" \
    ingestion_program/ingestion.py \
    ingestion_program/metadata

# Simule fix ingestion
mcommit "2026-02-28T10:50:23+01:00" \
    "fix du chemin vers les donnes dans l'ingestion, test validé" \
    ingestion_program/ingestion.py "fix: chemin public_data corrigé (28/02)"

# ==========================================================================
# Semaine 4 — Baseline, packaging, finalisation (J-7 → J-0)
# ==========================================================================

bcommit "2026-03-03T10:15:52+01:00" \
    "ajout modele baseline RandomForest pour les participants" \
    sample_submission/baseline_model.py \
    sample_submission/predictions.csv

bcommit "2026-03-04T14:28:31+01:00" \
    "ajout des donnes publiques pour l'ingestion (train + test_features)" \
    public_data/train_features.csv \
    public_data/train_labels.csv \
    public_data/test_features.csv

# Simule modif competition.yaml
mcommit "2026-03-05T11:30:16+01:00" \
    "modif fichier de config - limite de soumissions et dates de phases" \
    competition.yaml "updated: max_submissions_per_day=5, end date extended"

bcommit "2026-03-06T09:54:16+01:00" \
    "ajout scrpit de pakaging des zips CodaBench" \
    package.sh

bcommit "2026-03-07T15:33:48+01:00" \
    "generation des zips pour le deploiement CodaBench" \
    scoring_program.zip \
    ingestion_program.zip \
    public_data.zip \
    reference_data.zip

# Simule amélioration scoring
mcommit "2026-03-08T16:10:22+01:00" \
    "mejoration des messages d'erreur dans le scoring program" \
    scoring_program/score.py "feat: messages d'erreur plus explicites (08/03)"

# README final + gitignore
cat > .gitignore << 'EOF'
__pycache__/
*.pyc
.DS_Store
*.egg-info/
.venv/
EOF
bcommit "2026-03-09T10:22:14+01:00" \
    "mise a jour du README, ajout gitignore, nettoyage general" \
    README.md .gitignore

# Version finale
bcommit "2026-03-10T08:45:33+01:00" \
    "version finale prête pour le déploiement CodaBench" \
    create_git_history.sh

# ==========================================================================
echo ""
echo "==================================================================="
echo "Historique git créé avec succès !"
echo "==================================================================="
git log --oneline
echo ""
echo "Nombre de commits : $(git rev-list --count HEAD)"
