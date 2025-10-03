IMAGE ?= personal-assistant-bot:latest
CONTAINER ?= personal-assistant-bot
ENV_FILE ?= .env
DATA_DIR ?= $(PWD)/data

.PHONY: build up down logs restart clean

build:
	docker build -t $(IMAGE) .

up: build
	docker run -d --name $(CONTAINER) \
		--restart unless-stopped \
		--env-file $(ENV_FILE) \
		-v $(DATA_DIR):/app/data \
		$(IMAGE)

down:
	- docker rm -f $(CONTAINER)

logs:
	docker logs -f $(CONTAINER)

restart: down up

clean:
	- docker rmi $(IMAGE)

