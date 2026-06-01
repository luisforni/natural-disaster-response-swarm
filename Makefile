.DEFAULT_GOAL := help

IMAGE := disaster-response-swarm

.PHONY: help build bogota medellin test shell logs clean

help:
	@echo ""
	@echo "  Disaster Response Swarm — Docker commands"
	@echo ""
	@echo "  make build        Build the Docker image"
	@echo "  make bogota       Run Bogotá earthquake scenario  (M6.8, 5 zones)"
	@echo "  make medellin     Run Medellín earthquake scenario (M6.2, 3 zones)"
	@echo "  make test         Run unit tests inside container"
	@echo "  make shell        Open a shell in the runtime container"
	@echo "  make clean        Remove containers and images"
	@echo ""

build:
	docker compose build

bogota: build
	docker compose run --rm swarm bogota

medellin: build
	docker compose run --rm swarm medellin

test: build
	docker compose run --rm test

shell: build
	docker compose run --rm --entrypoint /bin/bash swarm

clean:
	docker compose down --rmi local --volumes --remove-orphans
