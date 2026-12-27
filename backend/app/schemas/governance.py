from pydantic import BaseModel

from app.schemas.kpi import DatasetRef


class SourceRead(BaseModel):
    code: str
    name: str
    institution: str
    url: str | None = None
    license: str | None = None
    access_notes: str | None = None
    is_official: bool
    connector_status: str
    last_verified_at: str | None = None
    dataset_count: int = 0


class DatasetRead(DatasetRef):
    description: str | None = None
    publication_date: str | None = None
    download_date: str | None = None
    transformations: str | None = None
    observation_count: int = 0


class GovernanceSummary(BaseModel):
    source_count: int
    dataset_count: int
    public_real_datasets: int
    authorized_business_datasets: int
    synthetic_demo_datasets: int
    simulated_scenario_datasets: int


class GovernanceOverview(BaseModel):
    summary: GovernanceSummary
    sources: list[SourceRead]
    datasets: list[DatasetRead]
    policy_notes: list[str]
