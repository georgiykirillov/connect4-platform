# connect4 platform

**An extensible Connect Four game platform built on Python with FastAPI.**

## Command cheat sheet

| Command | Description |
|-|-|
| nix develop | Enter shell |
| uvicorn web.app:app --reload | Run the app |
| ruff check . | Lint code |
| ruff format . | Format code |
| mypy src/ | Type checking |
| pytest | Run tests |
| nix build .#dockerImage | Build Docker image |
| docker load < result | Load Docker image |
| docker compose -f docker-compose-prod.yml up -d | Run Docker image |
| docker compose -f docker-compose-prod.yml down | Stop Docker image |
| docker compose -f docker-compose-prod.yml down -v | Stop Docker image and reset the database |

## Requirements
(not really, but it's easier if you do that)

- [Nix](#nix) with flakes enabled
- [Docker](#docker) with docker compose
- On Windows: [WSL2](#wsl2)

### Nix

To install Nix, run the following command:

> curl -fsSL https://install.determinate.systems/nix | sh -s -- install

If you're on Windows, make sure to use [WSL2](#wsl2) to install and run Nix inside it.
Flakes will be enabled by default when installing with this method.

### Docker

Download Docker Desktop from [the official website](https://docs.docker.com/desktop), this is easy.

And make sure to install [WSL2](#wsl2) beforehand.

### WSL2

Run the following command as an administrator:

> wsl --install

This automatically installs WSL2 with Ubuntu. You can then open it from the start menu. Only run the nix commands and use the shell there. You can also install a WSL VSCode extension.

## Development

First of all, clone the repo by running this command:

> git clone https://github.com/georgiykirillov/connect4-platform

### Shell

To start the shell, run this inside project root:

> nix develop

This will automatically install all the needed dependencies and generate a `.env` file. Then it will launch a shell where all the environmental variables are set. Make sure you already have Docker up and running.

Basically, you now can run and test our application.

### Running the app

Use the following command:

> uvicorn web.app:app --reload

It will be available on `http://localhost:8000`. API docs are on `http://localhost:8000/docs`.

### Code quality and linting

Use these commands:

> ruff check .

> ruff format --check .

> mypy src/

### Running tests

Use this command:

> pytest

## Deployment

You need a generated `.env` file in your project root. The easiest way to get it is to run [the shell](#shell) at least once. But please, stop it before running everything stated here.

### Building and loading docker image

Run the following:

> nix build .#dockerImage

> docker load < result

### Starting and testing the image

Run this:

> docker compose -f docker-compose-prod.yml up -d

The API is then exposed on port 8000.

### Stopping the image

Run this:

> docker compose -f docker-compose-prod.yml down

To also reset the database, run this:

> docker compose -f docker-compose-prod.yml down -v
