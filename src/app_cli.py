import typer

app = typer.Typer(
    name="hydrorag",
    help="HydroRAG-IL: Talk-to-DB over Israeli water and environment datasets.",
)


@app.command()
def ingest_kinneret() -> None:
    """Load and process Kinneret water level data."""
    from ingestion.load_kinneret import run_kinneret_ingestion

    run_kinneret_ingestion()


@app.command()
def ask(question: str) -> None:
    """Ask a natural-language question (not yet implemented)."""
    typer.echo("Talk-to-DB pipeline is not yet implemented.")
    typer.echo(f"Question received: {question}")
