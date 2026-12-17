"""Explicit cloud schema initialization and non-destructive SQLite import."""

import argparse
from hashlib import sha256
import os
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.engine import make_url

from database.database import Base, database_engine
from database import models
from src.api.storage import MIMES, original_path


def migrate(source_path, image_root, target, objects):
    source=database_engine(f"sqlite:///{source_path.resolve().as_posix()}?mode=ro&uri=true")
    tables=Base.metadata.sorted_tables
    with source.connect() as read, target.begin() as write:
        if any(write.scalar(select(func.count()).select_from(table)) for table in tables):
            raise ValueError("Use an empty destination. Existing records will not be overwritten.")
        for row in read.execute(select(models.UploadedImage.__table__)).mappings():
            data=original_path(image_root,row["path"]).read_bytes()
            if sha256(data).hexdigest()!=row["sha256"]:
                raise ValueError("Source image failed checksum verification.")
            key="images/"+row["path"]
            try:
                existing=objects.get(key,len(data))
            except FileNotFoundError:
                objects.put(key,data,MIMES[row["format"]])
            else:
                if sha256(existing).hexdigest()!=row["sha256"]:
                    raise ValueError("Destination object differs. Existing data will not be overwritten.")
        for table in tables:
            # Restore crop baseline pointers after every referenced image has been copied.
            rows=[dict(row) for row in read.execute(select(table)).mappings()]
            if table.name=="crops":
                baselines={row["id"]:row["baseline_image_id"] for row in rows}
                for row in rows:
                    row["baseline_image_id"]=None
            if rows:
                write.execute(table.insert(),rows)
        crop=models.Crop.__table__
        for crop_id,image_id in baselines.items():
            if image_id:
                write.execute(crop.update().where(crop.c.id==crop_id).values(baseline_image_id=image_id))


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--sqlite",type=Path)
    cli.add_argument("--images",type=Path)
    args=cli.parse_args()
    if bool(args.sqlite)!=bool(args.images):
        cli.error("Provide both --sqlite and --images for import.")
    url=os.environ["CROPSHIELD_DATABASE_URL"]
    if make_url(url).get_backend_name() not in ("postgres","postgresql"):
        cli.error("Destination must be PostgreSQL.")
    engine=database_engine(url)
    Base.metadata.create_all(engine)
    if args.sqlite:
        from src.api.object_storage import PrivateObjects
        migrate(args.sqlite,args.images,engine,PrivateObjects())
    print("PostgreSQL schema ready.")


if __name__=="__main__":
    main()
