"""Application configuration and constants."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    port: int = 8080
    allowed_origins: str = ""
    rate_limit_per_minute: int = 60
    # Reserved config flags; LLM narration is inactive in the deterministic pipeline.
    enable_llm_narration: bool = False
    llm_api_key: str = ""
    google_maps_api_key: str = ""

    data_dir: Path = Path(__file__).resolve().parent / "data"
    web_dist_dir: Path = Path(__file__).resolve().parent.parent / "web" / "dist"

    # Priority scoring weights (must sum to 1.0)
    weight_damage: float = 0.35
    weight_population: float = 0.30
    weight_vulnerability: float = 0.15
    weight_isolation: float = 0.20

    # Georeferencing evaluation noise parameters (1-sigma)
    georef_noise_horiz_m: float = 2.5
    georef_noise_navic_m: float = 2.0
    georef_noise_gps_m: float = 2.5
    georef_noise_multi_m: float = 1.5
    georef_noise_height_m: float = 1.5
    georef_noise_heading_deg: float = 1.0
    georef_noise_pitch_deg: float = 0.5
    georef_noise_pixel_px: float = 2.0
    georef_eval_seed: int = 42

    max_body_bytes: int = 65536

    @property
    def cors_origins(self) -> list[str]:
        """Parse comma-separated CORS origins."""
        if not self.allowed_origins.strip():
            return []
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def scoring_weights(self) -> dict[str, float]:
        """Return scoring weights dictionary."""
        return {
            "damage": self.weight_damage,
            "population_exposure": self.weight_population,
            "vulnerability": self.weight_vulnerability,
            "isolation": self.weight_isolation,
        }


settings = Settings()
