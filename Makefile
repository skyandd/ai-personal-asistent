IMAGE ?= personal-assistant-bot:latest
COMPOSE ?= docker compose

.PHONY: build up down logs restart clean

build:
	docker build -t $(IMAGE) .

up:
	$(COMPOSE) up -d --build

down:
	- $(COMPOSE) down -v

logs:
	$(COMPOSE) logs -f

restart:
	$(COMPOSE) restart

clean:
	- docker rmi $(IMAGE) || true

