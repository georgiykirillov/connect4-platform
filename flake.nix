{

	description = "Extensible Connect Four game platform";

	inputs = {

		nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";

		flake-utils.url = "github:numtide/flake-utils";

		pyproject-nix = {
			url = "github:pyproject-nix/pyproject.nix";
			inputs.nixpkgs.follows = "nixpkgs";
		};

		uv2nix = {
			url = "github:pyproject-nix/uv2nix";
			inputs.pyproject-nix.follows = "pyproject-nix";
			inputs.nixpkgs.follows = "nixpkgs";
		};

	};

  	outputs = { self, nixpkgs, flake-utils }:

		flake-utils.lib.eachDefaultSystem (system:

			let

				pkgs = nixpkgs.legacyPackages.${system};
				pyPkgs = pkgs.python315Packages;

				appDeps = with pyPkgs; [
					fastapi
					uvicorn
					websockets
					sqlalchemy
					asyncpg
					pwdlib
					argon2-cffi
					pyjwt
				];

				connect4App = pyPkgs.buildPythonApplication {

					pname = "connect4-platform";
					version = "0.1.0";
					pyproject = true;

					src = ./.;

					build-system = [ pyPkgs.hatchling ];

					dependencies = appDeps;

					pythonImportsCheck = [ "web" "db" "api" "engine" ];

				};

			in

			{

				devShells.default = pkgs.mkShell {
					packages = appDeps ++ [
						pyPkgs.pytest
						pyPkgs.ruff
						pyPkgs.mypy
						pkgs.postgresql_18
						pkgs.openssl
					];
					env.PYTHONPATH = "src";
					shellHook = ''
						if [ ! -f .env ]; then
							cat <<EOF > .env
							POSTGRES_USER=connect4
							POSTGRES_PASSWORD=CHANGEME
							POSTGRES_DB=connect4
							POSTGRES_HOST=127.0.0.1
							POSTGRES_PORT=5432
							DATABASE_URL=postgresql+asyncpg://''${POSTGRES_USER}:''${POSTGRES_PASSWORD}@''${POSTGRES_HOST}:''${POSTGRES_PORT}/''${POSTGRES_DB}
							SECRET_KEY=$(openssl rand -hex 32)
							COOKIE_SECURE=0
							EOF
						fi

						set -a
						source .env
						set +a

						if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
							if [ -f docker-compose.yml ]; then
								docker compose up -d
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
					'';
				};

				packages.dockerImage = pkgs.dockerTools.buildLayeredImage {
					name = "connect4-docker";
					tag = "latest";
					contents = [ connect4App ];
					config = {
						Cmd = [
							"${connect4App}/bin/uvicorn"
							"web.app:app"
							"--host" "0.0.0.0"
							"--port" "8000"
						];
						ExposedPorts = {
							"8000/tcp" = {};
						};
					};
				};

			};

		)

}
