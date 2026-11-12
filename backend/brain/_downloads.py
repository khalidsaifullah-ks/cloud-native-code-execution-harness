from DB import download_archive, get_run


async def get_project_archive(run_id: str) -> bytes | None:
    row = await get_run(run_id)
    if not row or not row.get("archive_key"):
        return None
    return await download_archive(row["archive_key"])
