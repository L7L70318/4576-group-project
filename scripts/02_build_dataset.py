"""Build all required processed tables from cached raw inputs."""
from project.preparation import prepare_data

if __name__ == "__main__":
    prepare_data(download=False)
