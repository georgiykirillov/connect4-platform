if [ ! -f .env ]; then

	echo ".env is missing!"

	cat <<- EOF > .env
		POSTGRES_PASSWORD=CHANGEME
		POSTGRES_USER=connect4
		POSTGRES_DB=connect4
		SECRET_KEY=$(openssl rand -hex 32)
	EOF

	cat <<- 'EOF' >> .env
		DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@127.0.0.1:5433/${POSTGRES_DB}
	EOF

	echo "set up .env"
	echo "change POSTGRES_PASSWORD and reload the shell!"

fi

set -a
source .env
set +a

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
	if [ -f docker-compose.yml ]; then
		docker compose up -d --remove-orphans >/dev/null 2>&1
		trap "docker compose down >/dev/null 2>&1" EXIT
	else
		echo "docker-compose.yml is missing!"
	fi
else
	echo "docker isn't running!"
	echo "install and start docker"
	echo "then run: docker compose up -d"
	echo "to start postgres"
fi

echo "hi there :)"
echo "read the README.md if you haven't yet"
echo "run: uvicorn web.app:app --reload"
