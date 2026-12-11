# trino-basic-auth-lab

Trino with file-based password authentication over HTTPS, run with Docker Compose.

## Why

Trino's password authentication requires HTTPS. This lab is a small, working example of the whole setup: a self-signed keystore, a bcrypt password file and secrets read from an `.env` file. The generated files are kept out of git.

## What it does

`docker-compose.yml` starts one Trino node, which acts as coordinator and also runs queries. It uses the official `trinodb/trino` image pinned to version 448.

- Trino serves HTTPS on port 8443, published on `127.0.0.1` only. Every request to that port must send HTTP Basic authentication, which Trino checks against the password file.
- The plain HTTP listener on port 8080 is not published. The container's healthcheck uses it.
- The `tpcds` catalog provides generated tables for test queries.

## Architecture

```mermaid
flowchart LR
    client["Client: Trino CLI, DBeaver or browser"] -->|"HTTPS :8443 with Basic auth"| trino["Trino container"]
    config["trino/config (committed)"] -.->|"bind mount"| trino
    secrets["trino/extra-config (generated, git-ignored)"] -.->|"bind mount"| trino
```

## Quickstart

### Prerequisites

- Docker with Docker Compose
- OpenSSL
- Keytool (included in the JDK)
- htpasswd (part of `apache2-utils` on Debian/Ubuntu and `httpd-tools` on Fedora/RHEL)
- [uv](https://docs.astral.sh/uv/), only to run the tests

### 1. Create the environment file

```
cp sample.env .env
```

### 2. Set the shared secret

The shared secret protects traffic between Trino nodes. Generate a value and put it in `.env` as `TRINO_SHARED_SECRET`:

```
openssl rand -base64 512 | tr -d '\n'
```

### 3. Choose the keystore password

Set `TRINO_HTTPS_KEYSTORE_KEY` in `.env` to a password of your choice. Use letters and digits only, because the commands below read the value from the shell.

### 4. Create the keystore

This creates a self-signed certificate in `./trino/extra-config/keystore.jks`. The command first loads `.env` into the shell, so the password is not typed twice:

```
set -a && . ./.env && set +a
keytool -genkeypair -alias trino -keyalg RSA -keysize 2048 -validity 365 \
  -dname "CN=localhost" -ext "SAN=dns:localhost,ip:127.0.0.1" \
  -keystore ./trino/extra-config/keystore.jks \
  -storepass "$TRINO_HTTPS_KEYSTORE_KEY"
```

To check the keystore:

```
keytool -list -v -keystore ./trino/extra-config/keystore.jks -storepass "$TRINO_HTTPS_KEYSTORE_KEY"
```

### 5. Create the password file

This creates `./trino/extra-config/password.db` with one user, `admin`. `htpasswd` asks for the password. Choose it now. It is not stored in `.env`.

```
touch ./trino/extra-config/password.db
htpasswd -B -C 10 ./trino/extra-config/password.db admin
```

### 6. Start Trino

```
docker compose up
```

### 7. Connect

Trino uses the self-signed certificate, so clients must skip certificate verification. A browser shows a warning for the same reason. Port 8443 is bound to `127.0.0.1`, so these commands work only from the machine running Docker.

- **Trino CLI:** run `trino https://localhost:8443 --user admin --password --insecure`, then enter the password.
- **DBeaver:** use the JDBC URL `jdbc:trino://localhost:8443?SSL=true&SSLVerification=NONE`, with the user `admin` and the password.
- **Web UI:** open `https://localhost:8443` and log in as `admin`. The query history is available there.

## Tests

The static tests read repository files only. They check the Compose file, the Trino configuration, `sample.env`, the project naming, the GitHub Actions workflow and the git ignore rules. They do not start Docker or contact a server.

```
uv sync --locked
uv run ruff check
uv run ruff format --check
uv run pytest
```

The integration tests talk to a running stack and are skipped by default. After `docker compose up`, run them with:

```
TRINO_PASSWORD=<admin password> uv run pytest --run-integration
```

`TRINO_USER` defaults to `admin` and `TRINO_URL` to `https://localhost:8443`. The tests do not verify the self-signed certificate.

## Design decisions and limits

- **Secrets stay out of git.** `.env`, `trino/extra-config/keystore.jks` and `trino/extra-config/password.db` are created on your machine and are git-ignored. Compose passes the shared secret and keystore password into the container, and the Trino configuration reads them with `${ENV:...}`, so they are not written into the config files.
- **No password in the repository.** You choose the `admin` password when you create the password file.
- **Earlier commits contain a demo password file.** It was removed from the tree in `abc0a86`, but history was not rewritten, so it is still in git history. Do not reuse it.
- **Self-signed certificate.** It is for local use only. Use a certificate from a trusted certificate authority for anything else.
- **Password file.** Trino reads one file of bcrypt hashes. Adding or removing users means editing that file.
- **Pinned image.** `trinodb/trino:448` is an exact release, not `latest`. Newer releases exist. Before upgrading, run the stack and the integration tests on the new version and check that the configuration keys still apply.
- **Local only.** Port 8443 is published on `127.0.0.1`, so only the machine running Docker can reach Trino. The password you set is a demo credential for this lab. Do not change the mapping to a public or shared interface.
- **Memory.** The JVM heap is set to 4 GB in `trino/config/jvm.config`. Lower it on a machine with less memory.
- **Single node.** The node is both coordinator and worker. This is not a cluster setup.
- **Static tests check configuration only.** They do not show that the stack starts. Use the integration tests for that.

## License

Apache-2.0. See [LICENSE](LICENSE).
