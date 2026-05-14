

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
     "sqlite+libsql:///embedded.db",
     connect_args={
         "sync_url": "libsql://coll-3b0d646ba9ee4f91a0fe00780d5bf3bb-mayson.aws-ap-south-1.turso.io",
         "auth_token": "eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJpYXQiOjE3Nzg3NDk0ODMsInAiOnsicm9hIjp7Im5zIjpbIjAxOWUyNWJiLTIyMDEtN2NhMC1iMzVjLTExNmYyZTQwM2RlZiJdfSwicnciOnsibnMiOlsiMDE5ZTI1YmItMjIwMS03Y2EwLWIzNWMtMTE2ZjJlNDAzZGVmIl19fSwicmlkIjoiYTE2MzAwNmQtZjc2MS00NjI1LWE3ZDUtYWE1OWU1OTVhYTVhIn0.HLoJUoKXFwNqBcl07nBJjastEmK1ea1ki_zyttGYt_hAcZUG1e4tJC2KH0eZQ01ZdcrVm-PL8GmncLvlgMkgBw",
     },
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, expire_on_commit=False)
Base = declarative_base()

