from setuptools import setup, find_packages

setup(
    name="myproject",
    version="0.1.0",
    packages=find_packages(),  # automatically finds "scripts" as a package
    install_requires=[
        "ipython==8.12.3",
	"itables==2.5.2",
	"pandas==2.3.2",
	"questionary==2.1.1",
	"Requests==2.32.5",
	"scikit_learn==1.7.2"
    ],
)