up:        ; docker compose up --build
migrate:   ; docker compose run --rm web python manage.py migrate
makemigrations: ; docker compose run --rm web python manage.py makemigrations
roles:     ; docker compose run --rm web python manage.py seed_roles
superuser: ; docker compose run --rm web python manage.py createsuperuser
test-pure: ; python -m unittest apps.content.tests.test_workflow -v
test:      ; pytest
lint:      ; ruff check . && mypy apps
scan:      ; pip-audit -r requirements.txt
export:    ; docker compose run --rm web python manage.py export_static
