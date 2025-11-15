from setuptools import setup, find_packages

setup(
    name="youtube_analyzer",
    version="0.1.0",
    description="YouTube content analysis toolkit",
    author="Romil de Pala",
    packages=find_packages(),
    install_requires=[
        "google-auth-oauthlib",
        "google-api-python-client",
        "yt-dlp",
        "openai",
        "pillow",
    ],
    entry_points={
        "console_scripts": [
            "analyze-video=scripts.analyze_video:main",
            "scrape-video=scripts.scrape_video:main",
        ],
    },
) 