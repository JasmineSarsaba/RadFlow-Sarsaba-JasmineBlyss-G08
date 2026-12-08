#!/usr/bin/env bash
# Render build script. Exit immediately if any command fails.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py seed_radflow_demo
python manage.py create_demo_accounts
