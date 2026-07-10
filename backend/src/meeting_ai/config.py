"""Configuration loader for Meeting AI"""

import yaml
from pathlib import Path
from meeting_ai.shared.log.logger import logger

class Config:
    """Load and provide access to YAML configuration"""

    _instance = None
    _config = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance

    @classmethod
    def _merge_dicts(cls, base, override):
        """Recursively merge override dict into base dict"""
        result = base.copy()
        for key, value in override.items():
            if isinstance(value, dict) and key in result and isinstance(result[key], dict):
                result[key] = cls._merge_dicts(result[key], value)
            else:
                result[key] = value
        return result

    @classmethod
    def load(cls):
        """Load configuration from config.yaml, optionally merged with config.local.yaml"""
        if cls._config is not None:
            return cls._config

        # Look for config files in project root (parent of src/)
        backend_root = Path(__file__).parent.parent.parent
        config_file = backend_root / 'config.yaml'
        config_local_file = backend_root / 'config.local.yaml'

        if not config_file.exists():
            logger.warning(f"Config file not found at {config_file}, using defaults")
            cls._config = {
                'audio': {
                    'sample_rate': 16000,
                    'channels': 2,
                    'chunk_seconds': 5,
                    'dtype': 'float32'
                },
                'recording': {
                    'auto_start': False,
                    'output_dir': '../transcripts',
                    'delete_chunks_after_transcription': False,
                    'audio_chunks_subdir': 'audio_chunks',
                    'separate_source_files': True,
                    'stream_block_seconds': 0.5,
                    'rotate_min_seconds': 8.0,
                    'rotate_silence_seconds': 0.8,
                    'rotate_force_max_seconds': 90.0,
                },
                'whisper': {
                    'model': 'base.en',
                    'language': 'en',
                    'device': 'cpu',
                    'compute_type': 'int8',
                    'diarization_source': 'all',
                },
                'speaker_matching': {
                    'pyannote_similarity_threshold': 0.82,
                    'fallback_similarity_threshold': 0.90,
                    'chunk_similarity_threshold': 0.88,
                    'force_new_system_audio_without_pyannote': False,
                },
                'transcript': {
                    'cross_source_dedup_enabled': True,
                    'cross_source_dedup_window_seconds': 12.0,
                    'cross_source_dedup_similarity': 0.92,
                    'cross_source_dedup_min_chars': 16,
                },
                'summary': {
                    'enabled': True,
                    'api_url': 'https://api.openai.com/v1/chat/completions',
                    'api_key': '',
                    'api_key_env_name': 'OPENAI_API_KEY',
                    'model': 'gpt-4o-mini',
                    'temperature': 0.2,
                    'max_input_chars': 12000,
                    'max_output_tokens': 220,
                    'sentence_count': 4,
                },
                'logging': {
                    'level': 'INFO',
                },
                'web': {
                    'host': '0.0.0.0',
                    'port': 8000,
                }
            }
        else:
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    cls._config = yaml.safe_load(f) or {}
                logger.info(f"Configuration loaded from {config_file}")
            except Exception as e:
                logger.error(f"Error loading config file: {e}")
                cls._config = {}

        # Merge local config overrides if they exist
        if config_local_file.exists():
            try:
                with open(config_local_file, 'r', encoding='utf-8') as f:
                    local_config = yaml.safe_load(f) or {}
                cls._config = cls._merge_dicts(cls._config, local_config)
                logger.info(f"Local configuration merged from {config_local_file}")
            except Exception as e:
                logger.warning(f"Error loading local config file: {e}")

        return cls._config

    @classmethod
    def get(cls, key_path, default=None):
        """
        Get a config value by dot-notation path.

        Examples:
            Config.get('audio.sample_rate')
            Config.get('recording.delete_chunks_after_transcription', True)
        """
        config = cls.load()
        keys = key_path.split('.')
        value = config

        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
                if value is None:
                    return default
            else:
                return default

        return value if value is not None else default

    @classmethod
    def get_section(cls, section):
        """Get an entire configuration section"""
        config = cls.load()
        return config.get(section, {})

    @classmethod
    def reset(cls):
        """Reset configuration cache (for testing)"""
        cls._config = None


def load_config():
    """Convenience function to load configuration"""
    return Config.load()


def get_config(key_path, default=None):
    """Convenience function to get a config value"""
    return Config.get(key_path, default)

