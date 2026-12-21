import os
import yaml
from typing import Any, Dict
from pathlib import Path

from core.logger import get_logger
from config.action_map_validator import validate_action_map
from config.bucket_target_validator import (
    BucketTargetValidationError,
    validate_bucket_security_targets,
)

from models.account_config import (
    AccountConfig,
    PositionLimits,
    AccountSettings,
)

logger = get_logger(__name__)

class ConfigLoader:
    def __init__(self, config_path: str = None):
        from pathlib import Path
        import os

        # FILE: src/config/config_loader.py
        # This ensures config_path ALWAYS exists

        if config_path is None:
            base_dir = Path(__file__).resolve().parents[2]
            config_path = str(base_dir / "src/config/config.yaml")

        self.config_path = config_path  # 🔥 REQUIRED (this is what is missing)

        self.config_dir = os.path.dirname(__file__)

        self.config = {}

    def load(self) -> Dict[str, Any]:
        # Load base config file
        with open(self.config_path, "r") as f:
            base_config = yaml.safe_load(f) or {}

        self.config = {
            "system": self._load_system_configs(),
            "accounts": self._load_account_configs(),
        }

        # Optional merge with base YAML if needed
        self.config.update(
            {k: v for k, v in base_config.items() if k not in self.config}
        )

        # Backward compatibility layer (for legacy flat access)
        self._inject_legacy_flattened_config()

        return self.config

    # -----------------------------
    # SYSTEM CONFIG LOADER
    # -----------------------------
    def _load_system_configs(self) -> Dict[str, Any]:
        system_dir = os.path.join(self.config_dir, "system")

        if not os.path.exists(system_dir):
            return {}

        system = {}

        for file in os.listdir(system_dir):
            if file.endswith(".yaml"):
                key: str = file.replace(".yaml", "")
                config_path: str = os.path.join(system_dir, file)
                config_data: Any = self._load_yaml(config_path)

                # Validate the transaction action map before making it
                # available to the rest of CycleGuard.
                if key == "action_map":
                    validate_action_map(config_data)

                system[key] = config_data
        self._merge_signal_configs(system)
        return system	
		

    def _merge_signal_configs(self, system: Dict[str, Any]) -> None:
        """
        Merge dedicated signal configuration files into the regime registry.

        Configuration ownership:
            - regime.yaml owns signal registration, class_path, and enabled.
            - signals/<signal_name>.yaml owns signal-specific settings.

        Migration behavior:
            - Signals without dedicated YAML files retain their existing
              regime.yaml settings.
            - Dedicated files must match a registered signal.
            - Dedicated files cannot override class_path or enabled.

        Raises:
            ValueError: If the regime registry or a signal configuration
                        has an invalid structure or prohibited settings.
            OSError: If the signal configuration directory cannot be read.
            yaml.YAMLError: If a signal YAML file cannot be parsed.
        """

        # --------------------------------------------------------------
        # 1. Locate and validate the central regime configuration.
        # --------------------------------------------------------------

        regime_config = system.get("regime")

        if regime_config is None:
            logger.info(
                "No regime.yaml configuration found. "
                "Skipping signal-specific configuration loading."
            )
            return

        if not isinstance(regime_config, dict):
            raise ValueError(
                "Invalid regime configuration: expected a dictionary "
                "loaded from regime.yaml."
            )

        regime_system = regime_config.get("regime_system")

        if not isinstance(regime_system, dict):
            raise ValueError(
                "Invalid regime.yaml: 'regime_system' must be a mapping."
            )

        signals = regime_system.get("signals")

        if not isinstance(signals, dict):
            raise ValueError(
                "Invalid regime.yaml: 'regime_system.signals' "
                "must be a mapping."
            )

        if not signals:
            logger.warning(
                "The regime signal registry is empty. "
                "No signal-specific configurations will be loaded."
            )
            return

        # --------------------------------------------------------------
        # 2. Locate the dedicated signal configuration directory.
        # --------------------------------------------------------------

        signals_dir = os.path.join(self.config_dir, "signals")

        if not os.path.exists(signals_dir):
            logger.info(
                "Signal configuration directory does not exist: %s. "
                "Using settings from regime.yaml.",
                signals_dir,
            )
            return

        if not os.path.isdir(signals_dir):
            raise ValueError(
                "Signal configuration path exists but is not a directory: "
                f"{signals_dir}"
            )

        logger.info(
            "Loading signal-specific configurations from: %s",
            signals_dir,
        )

        # --------------------------------------------------------------
        # 3. Discover dedicated signal YAML files.
        # --------------------------------------------------------------

        try:
            filenames = sorted(os.listdir(signals_dir))
        except OSError:
            logger.exception(
                "Unable to list signal configuration directory: %s",
                signals_dir,
            )
            raise

        signal_files = [
            filename
            for filename in filenames
            if filename.endswith(".yaml")
        ]

        if not signal_files:
            logger.info(
                "No dedicated signal YAML files found in %s. "
                "All signals will continue using regime.yaml settings.",
                signals_dir,
            )
            return

        logger.info(
            "Discovered %d dedicated signal configuration file(s).",
            len(signal_files),
        )

        # --------------------------------------------------------------
        # 4. Validate and merge each dedicated signal configuration.
        # --------------------------------------------------------------

        for filename in signal_files:
            signal_name = filename.removesuffix(".yaml")
            file_path = os.path.join(signals_dir, filename)

            logger.debug(
                "Processing signal configuration '%s' from %s.",
                signal_name,
                file_path,
            )

            # A dedicated file must correspond to a registered signal.
            if signal_name not in signals:
                message = (
                    f"Signal configuration '{filename}' does not match "
                    "any signal registered in regime.yaml."
                )

                logger.error(message)
                raise ValueError(message)

            signal_config = signals[signal_name]

            if not isinstance(signal_config, dict):
                message = (
                    f"Invalid registry entry for signal '{signal_name}': "
                    "expected a mapping."
                )

                logger.error(message)
                raise ValueError(message)

            # Load the dedicated YAML file.
            try:
                dedicated_config = self._load_yaml(file_path)
            except (OSError, yaml.YAMLError):
                logger.exception(
                    "Failed to load signal configuration '%s'.",
                    file_path,
                )
                raise

            # The file must have exactly one root key matching its filename.
            if set(dedicated_config) != {signal_name}:
                message = (
                    f"Invalid structure in '{filename}'. "
                    f"Expected exactly one root key: '{signal_name}'."
                )

                logger.error(message)
                raise ValueError(message)

            settings = dedicated_config[signal_name]

            if not isinstance(settings, dict):
                message = (
                    f"Invalid settings in '{filename}': "
                    f"root key '{signal_name}' must contain a mapping."
                )

                logger.error(message)
                raise ValueError(message)

            # Registry metadata must remain centrally managed.
            prohibited_keys = {"class_path", "enabled"}.intersection(
                settings
            )

            if prohibited_keys:
                message = (
                    f"Signal configuration '{filename}' contains "
                    f"prohibited registry fields: "
                    f"{sorted(prohibited_keys)}."
                )

                logger.error(message)
                raise ValueError(message)

            # Update only after all validation for this file succeeds.
            signal_config.update(settings)

            logger.info(
                "Successfully merged dedicated configuration for "
                "signal '%s' (%d setting(s)).",
                signal_name,
                len(settings),
            )

        logger.info(
            "Signal configuration loading completed. "
            "Processed %d dedicated signal configuration file(s).",
            len(signal_files),
        )


    # -----------------------------
    # ACCOUNT CONFIG LOADER
    # -----------------------------

    def _load_account_configs(self) -> Dict[str, Any]:
        """
        Load account YAML files and validate bucket security targets.

        Known bucket-target configuration issues are logged as warnings
        during reconciliation. Unexpected errors are allowed to propagate.
        """
        account_dir = os.path.join(
            self.config_dir,
            "accounts",
        )

        if not os.path.exists(account_dir):
            return {}

        accounts: dict[str, AccountConfig] = {}

        for file in os.listdir(account_dir):
            if not file.endswith(".yaml"):
                continue

            key = file.replace(".yaml", "")
            file_path = os.path.join(account_dir, file)

            data = self._load_yaml(file_path)
            account_data = data["account"]

            bucket_mapping = data.get("bucket_mapping") or {}
            bucket_weights = data.get("bucket_weights") or {}
            security_targets = data.get("security_targets") or {}
			
            bucket_tolerance = data["bucket_tolerance"]

            try:
                validate_bucket_security_targets(
                    bucket_mapping=bucket_mapping,
                    bucket_weights=bucket_weights,
                    security_targets=security_targets,
                    bucket_tolerance=bucket_tolerance,
                    account_name=account_data["name"],
                )
            except BucketTargetValidationError as exc:
                logger.warning(
                    "Account '%s' in %s has bucket target "
                    "configuration issues. Loading continues "
                    "temporarily during reconciliation: %s",
                    account_data["name"],
                    file,
                    exc,
                )

            settings_data = data.get(
                "settings",
                {},
            )

            settings = AccountSettings(
                rebalance_frequency=settings_data.get(
                    "rebalance_frequency",
                    "monthly",
                ),
                allow_fractional_shares=settings_data.get(
                    "allow_fractional_shares",
                    True,
                ),
                enable_recovery_trims=settings_data.get(
                    "enable_recovery_trims",
                    True,
                ),
                enable_dynamic_deployment=settings_data.get(
                    "enable_dynamic_deployment",
                    True,
                ),
            )

            accounts[key] = AccountConfig(
                name=account_data["name"],
                display_name=account_data["display_name"],
                account_type=account_data["account_type"],
                risk_profile=account_data["risk_profile"],
                account_number=account_data["account_number"],
                institution=account_data["institution"],
                bucket_mapping=bucket_mapping,
                bucket_weights=bucket_weights,
                tolerance=data["tolerance"],
                bucket_tolerance=bucket_tolerance,
                security_targets=security_targets,
                position_limits=PositionLimits(
                    max_position_pct=data.get(
                        "position_limits",
                        {},
                    ).get(
                        "max_position_pct",
                        0.10,
                    ),
                    overrides=data.get(
                        "position_limits",
                        {},
                    ).get(
                        "overrides",
                        {},
                    ),
                ),
                settings=settings,
            )

        return accounts


    # -----------------------------
    # YAML LOADER
    # -----------------------------
    def _load_yaml(self, path: str) -> Dict[str, Any]:
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    # -----------------------------
    # LEGACY COMPATIBILITY
    # -----------------------------
    def _inject_legacy_flattened_config(self):
        # Flatten system keys for older tests expecting direct access
        system = self.config.get("system", {})
        for k, v in system.items():
            self.config[k] = v
