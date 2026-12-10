{

	description = "Extensible Connect Four game platform";

	inputs = {

		nixpkgs.url = "github:nixos/nixpkgs/nixos-unstable";

		flake-utils.url = "github:numtide/flake-utils";

	};

  	outputs = { self, nixpkgs, flake-utils }:

		flake-utils.lib.eachDefaultSystem (system:

			let

				pkgs = nixpkgs.legacyPackages.${system};
				python = pkgs.python314;
				pyPkgs = pkgs.python314Packages;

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

				connect4App = pyPkgs.buildPythonPackage {

					pname = "connect4-platform";
					version = "0.1.0";
					pyproject = true;

					src = ./.;

					build-system = [ pyPkgs.hatchling ];

					dependencies = appDeps;

					pythonImportsCheck = [ "web" "api" "engine" ];

				};

				pythonEnv = python.withPackages (ps: appDeps ++ [ connect4App ]);

			in

			{

				devShells.default = pkgs.mkShell {

					packages = appDeps ++ [
						pyPkgs.pytest
						pyPkgs.ruff
						pyPkgs.mypy
						pkgs.postgresql_17
						pkgs.openssl
					];

					env = {
						PYTHONPATH = "src";
						COOKIE_SECURE = 0;
					};

					shellHook = builtins.readFile ./dev-shell.sh;

				};

				packages.dockerImage = pkgs.dockerTools.buildLayeredImage {
					name = "connect4-docker";
					tag = "latest";
					contents = [ pythonEnv ];
					config = {
						Cmd = [
							"${pythonEnv}/bin/uvicorn"
							"web.app:app"
							"--host" "0.0.0.0"
							"--port" "8000"
						];
						ExposedPorts = {
							"8000/tcp" = {};
						};
					};
				};

			}

		);

}
