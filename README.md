# Basic Authentication with Trino

This repository provides an example of setting up basic authentication (username and password) for Trino, using environment variables and Docker Compose.


## Prerequisites

- Docker
- Docker Compose
- OpenSSL
- Keytool (included in the JDK)
- htpasswd (part of `apache2-utils` on Debian/Ubuntu and `httpd-tools` on Fedora/RHEL)


## Setup


### 1. Rename the environment file

Rename the `sample.env` file to `.env`:

```
mv sample.env .env
```


### 2. Configure environment variables

#### 2.1 TRINO_SHARED_SECRET

To set the `TRINO_SHARED_SECRET` variable in the `.env` file, run the following command and copy the output to the variable:

```
openssl rand -base64 512 | tr -d '\n'
```

#### 2.2 TRINO_HTTPS_KEYSTORE_KEY

Choose a password for the keystore and set the `TRINO_HTTPS_KEYSTORE_KEY` variable in the `.env` file. If desired, you can replace `changeit` with any other password when creating the keystore.


### 3. The keystore file

#### 3.1 Generate the keystore file
To generate the keystore file, run the following command. Replace `changeit` with the password you chose earlier, if necessary:

```
keytool -genkeypair -alias trino -keyalg RSA -keystore ./trino/extra-config/keystore.jks -storepass changeit -validity 365 -keysize 2048
```

Continue with the keystore creation process, following the instructions provided by your environment or tool. Typically, you can proceed through the steps by accepting the default settings until you reach a point where you are asked to confirm information or an action. At this juncture, when prompted to correctly fill in `Is CN=Unknown, OU=Unknown, O=Unknown, L=Unknown, ST=Unknown, C=Unknown,` respond with `yes`.

#### 3.2 Validate the keystore file

To validate the keystore file, run the following command. Replace `changeit` with the password you chose earlier, if necessary:

```
keytool -list -v -keystore ./trino/extra-config/keystore.jks -storepass changeit
```

### 4. Generate the password file

To create the password file `password.db`, execute the following commands. You can choose the password for the `admin` user after executing the commands:

```
touch ./trino/extra-config/password.db
htpasswd -B -C 10 ./trino/extra-config/password.db admin
```

### 5. Running

#### 5.1 Running Docker

After configuring the environment variables, generating the password file and generating the keystore file, run the following command to start Trino with Docker Compose:

```
docker compose up
```

#### 5.2 Using Trino CLI

For [Trino CLI](https://trino.io/docs/current/client/cli.html), use the following command:

```
trino https://localhost:8443 --user admin --password --insecure
```

After executing this command, use the chosen password when prompted.

#### 5.3 DBeaver

For DBeaver, use the following JDBC URL: `jdbc:trino://localhost:8443?SSL=true&SSLVerification=NONE`.
Enter the username `admin` and the chosen password.

#### 5.4 Web UI - Query history

Additionally, if accessing via a web browser at `https://localhost:8443`, using the username `admin` and the chosen password will grant access to the query history.


## Tests

The static tests check the Docker Compose file, the Trino configuration, `sample.env` and the git ignore rules. They read files only: they do not start Docker or contact a server. The project is managed with [uv](https://docs.astral.sh/uv/) and needs Python 3.10 or newer.

```
uv sync --locked
uv run pytest
```

The integration tests talk to a running stack and are skipped by default. After `docker compose up`, run them with:

```
TRINO_PASSWORD=<password> uv run pytest --run-integration
```

`TRINO_USER` defaults to `admin` and `TRINO_URL` to `https://localhost:8443`. The stack uses a self-signed certificate, so the tests do not verify it.
