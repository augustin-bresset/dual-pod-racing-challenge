#!/usr/bin/env bash
# Génère les 4 zips CodaBench pour le challenge Dual Pod Racing.
set -e
cd "$(dirname "$0")"

echo "=== Packaging Dual Pod Racing ==="

# ingestion_program.zip
echo "→ ingestion_program.zip"
cd ingestion_program
zip -r ../ingestion_program.zip ingestion.py simulator.py metadata maps/
cd ..

# scoring_program.zip
echo "→ scoring_program.zip"
cd scoring_program
zip -r ../scoring_program.zip score.py metadata
cd ..

# reference_data.zip  (cartes privées avec reference_time — non partagé)
echo "→ reference_data.zip"
cd reference_data
zip -r ../reference_data.zip maps/
cd ..

# public_data.zip  (5 cartes publiques + simulateur)
echo "→ public_data.zip"
cd public_data
zip -r ../public_data.zip maps/ simulator.py
cd ..

echo ""
echo "Zips générés :"
ls -lh ingestion_program.zip scoring_program.zip reference_data.zip public_data.zip

# competition_bundle.zip (à uploader directement sur CodaBench)
echo "→ competition_bundle.zip"
zip competition_bundle.zip competition.yaml ingestion_program.zip scoring_program.zip reference_data.zip public_data.zip

echo ""
echo "Zips générés :"
ls -lh ingestion_program.zip scoring_program.zip reference_data.zip public_data.zip competition_bundle.zip

echo ""
echo "→ Uploader competition_bundle.zip sur CodaBench"
