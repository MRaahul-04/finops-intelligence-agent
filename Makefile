.PHONY: run run-frontend test verify verify-sprint2 docker-up docker-down clean

run:
	cd backend && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-frontend:
	cd frontend && npm run dev

test:
	cd backend && pytest

verify:
	cd backend && python ../scripts/verify_sprint1.py

verify-sprint2:
	python scripts/verify_sprint2.py

docker-up:
	docker compose up --build

docker-down:
	docker compose down

clean:
	rm -rf backend/.pytest_cache backend/app/__pycache__ backend/data
