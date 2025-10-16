# SimpleMF - Django UCC Management

This is a Django-based web application for managing Unified Client Codes (UCC) with a backend powered by Django and a frontend for creating and managing UCC entries. The entire application is containerized using Docker for easy setup and deployment.

## Prerequisites

Before you begin, ensure you have Docker and Docker Compose installed on your system.

### Docker Installation

-   **Windows**: Download and install [Docker Desktop for Windows](https://docs.docker.com/desktop/install/windows-install/). It includes Docker Engine, Docker CLI client, Docker Compose, and more. It requires WSL 2 (Windows Subsystem for Linux 2).

    -   **Installing WSL 2**: If you don't have WSL 2, you can install it by opening PowerShell or Windows Command Prompt as an administrator and running this command:
        ```bash
        wsl --install
        ```
        This command will enable the necessary optional components, download the latest Linux kernel, set WSL 2 as your default, and install a Linux distribution for you (Ubuntu by default). After installation, it's a good idea to restart your machine. For more detailed instructions, see the [official Microsoft guide](https://docs.microsoft.com/en-us/windows/wsl/install).

-   **macOS**: Download and install [Docker Desktop for Mac](https://docs.docker.com/desktop/install/mac-install/). It's available for both Intel and Apple Silicon chips.

-   **Linux**: The installation varies by distribution. Follow the official instructions for your specific Linux distribution:
    -   [Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
    -   [Debian](https://docs.docker.com/engine/install/debian/)
    -   [CentOS](https://docs.docker.com/engine/install/centos/)
    -   [Fedora](https://docs.docker.com/engine/install/fedora/)

    After installing Docker Engine, you might need to perform some [post-installation steps for Linux](https://docs.docker.com/engine/install/linux-postinstall/), such as managing Docker as a non-root user.

### Docker Compose Installation

-   On **Windows** and **macOS**, Docker Compose is included with Docker Desktop, so no separate installation is needed.
-   On **Linux**, after installing Docker Engine, you need to install the Docker Compose plugin. Follow the [official instructions to install the Compose plugin](https://docs.docker.com/compose/install/linux/).

## Getting Started

Follow these steps to get the application up and running on your local machine.

### 1. Clone the Repository

First, clone this repository to your local machine:

```bash
git clone <your-repository-url>
cd simplemf
```

### 2. Build and Run the Docker Containers

The project includes a `docker-compose.yml` file in the `docker/` directory that defines the services, networks, and volumes for the application. It sets up a `web` service for the Django application and a `db` service for the PostgreSQL database.

To build the images and start the containers, run the following command from the root directory of the project:

```bash
docker compose -f docker/docker-compose.yml up --build
```

- `up`: This command starts the containers.
- `--build`: This flag forces Docker to rebuild the images from the `Dockerfile`, which is useful when you've made changes to the code or dependencies.

The first time you run this, Docker will download the necessary base images and build the application image, which may take a few minutes.

### 3. Apply Database Migrations

Once the containers are running, you need to apply the Django database migrations to set up the database schema. Open a **new terminal window** and run:

```bash
docker compose -f docker/docker-compose.yml exec web python manage.py migrate
```

- `exec`: This command executes a command inside a running container.
- `web`: This is the name of our Django application service defined in `docker-compose.yml`.

### 4. Create a Superuser

To access the Django admin interface, you need to create a superuser account:

```bash
docker compose -f docker/docker-compose.yml exec web python manage.py createsuperuser
```

Follow the prompts to set a username, email, and password for your admin account.

### 5. Access the Application

The application should now be running and accessible at the following URLs:

- **UCC Creation Wizard**: [http://localhost:8000/ucc/create/step1/](http://localhost:8000/ucc/create/step1/)
- **Django Admin Login**: [http://localhost:8000/admin/](http://localhost:8000/admin/)

## Stopping the Application

To stop the running containers, press `Ctrl+C` in the terminal where `docker-compose up` is running.

To stop and remove the containers completely, you can run:

```bash
docker compose -f docker/docker-compose.yml down
```

This will stop and remove the containers and the network created by `docker-compose`.


## Systematic Development & Merging Workflow

To ensure clean, organized, and collaborative development, follow this Git workflow:

### 1. Branch Structure

- **main** (or **master**): Production-ready code only.
- **develop**: Integration branch for features and fixes before release.
- **feature/xyz**, **bugfix/xyz**: Short-lived branches for each new feature or bugfix.

### 2. Step-by-Step Guide

#### a. Clone the Repository (if not already done)
```bash
git clone <your-repository-url>
cd simplemf
```

#### b. Create and Switch to the Develop Branch
```bash
git checkout -b develop origin/develop
# If develop does not exist yet:
git checkout -b develop
git push -u origin develop
```

#### c. Create a Feature or Bugfix Branch
```bash
# For a new feature:
git checkout -b feature/<feature-name>
# For a bugfix:
git checkout -b bugfix/<bug-description>
```

#### d. Make Changes and Commit
```bash
# Work on your code, then stage and commit:
git add .
git commit -m "Describe your changes"
```

#### e. Push Your Branch
```bash
git push -u origin feature/<feature-name>
# or
git push -u origin bugfix/<bug-description>
```

#### f. Create a Pull Request (PR)

- Go to your repository on GitHub/GitLab/Bitbucket.
- Open a PR from your feature/bugfix branch into **develop**.
- Request reviews, run tests, and resolve any issues.

#### g. Merge and Clean Up

- After approval and successful tests, merge the PR into **develop**.
- Delete the feature/bugfix branch after merging.

#### h. Release to Production

- When ready for release, open a PR from **develop** to **main** (or **master**).
- After review, merge to main and deploy.

### 3. Best Practices

- Keep feature branches focused and short-lived.
- Pull latest changes from **develop** before starting new work:
  ```bash
  git checkout develop
  git pull origin develop
  ```
- Write clear commit messages.
- Use PRs for all merges (avoid direct pushes to develop/main).
- Run tests and review code before merging.

---

## Additional Commands

- **Run a command in the web container**:
  ```bash
  docker compose -f docker/docker-compose.yml exec web <your-command>
  ```
- **View logs**:
  ```bash
  docker compose -f docker/docker-compose.yml logs -f
  ```
