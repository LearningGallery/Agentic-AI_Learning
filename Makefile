.PHONY: run test test-cov lint format seed docker-build docker-run clean

run:
	FLASK_ENV=development python app.py

test:
	FLASK_ENV=testing python -m pytest tests/ -v --tb=short

test-cov:
	FLASK_ENV=testing python -m pytest tests/ -v --cov=. --cov-report=html

lint:
	flake8 --max-line-length=120 --ignore=E501,W503 blueprints/ database/ models/ app.py config.py

format:
	black --line-length=120 blueprints/ database/ models/ app.py config.py

seed:
	FLASK_ENV=development python database/manage.py seed

docker-build:
	docker build -t spendly:latest .

# gunicorn binds 0.0.0.0:5000 inside the container, so publish host port 5001
# to container port 5000. Production config requires a non-SQLite DATABASE_URL
# and a Redis-backed session, so pass both (no real services are needed for a
# /health smoke test - connections are established lazily).
docker-run:
	docker run -p 5001:5000 \
		-e FLASK_ENV=production \
		-e SECRET_KEY=dev-secret \
		-e DATABASE_URL=postgresql://spendly:spendly@localhost:5432/spendly \
		-e REDIS_URL=redis://localhost:6379/0 \
		spendly:latest

clean:
	rm -rf __pycache__ **/__pycache__ .pytest_cache htmlcov .coverage
