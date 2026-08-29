from __future__ import annotations

import truststore

truststore.inject_into_ssl()

import asyncio
from datetime import datetime, timezone

import click

from viveka.orchestrator import run_pipeline


def _current_week() -> str:
    now = datetime.now(tz=timezone.utc)
    return f"{now.year}-W{now.isocalendar().week:02d}"


@click.group()
def cli() -> None:
    pass


@cli.command()
@click.option("--week", default=None, help="ISO week e.g. 2026-W20. Defaults to current week.")
@click.option("--dry-run", is_flag=True, help="Write the digest but don't record items to memory — safe to re-run repeatedly for the same week while iterating.")
def run(week: str | None, dry_run: bool) -> None:
    asyncio.run(_run(week or _current_week(), dry_run))


async def _run(week: str, dry_run: bool) -> None:
    click.echo(f"[viveka] Running pipeline for {week}{' (dry run)' if dry_run else ''}...")
    digest = await run_pipeline(week, dry_run=dry_run)
    if digest is None:
        click.echo("[viveka] No new items to digest this week. Exiting.")
        return
    click.echo(f"[viveka] Digest written -> digests/{week}.md")
    click.echo(f"[viveka] LinkedIn post written -> digests/{week}.linkedin.txt")
    click.echo(f"[viveka] HTML page written -> digests/{week}.html")
    click.echo("[viveka] Feed regenerated -> feed.xml")
