from pathlib import Path
import yaml
from ecommerce_intelligence.models.site_config import SiteConfig

def load_site_config(config_path: str) -> SiteConfig:
  path=Path(config_path)

  with path.open("r", encoding="utf-8") as file:
    config_data=yaml.safe_load(file)

  return  SiteConfig.model_validate(config_data)