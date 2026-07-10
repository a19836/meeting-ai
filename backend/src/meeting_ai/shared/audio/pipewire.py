import subprocess
import json
from meeting_ai.shared.log.logger import logger

class PipeWireManager:
    """Manage PipeWire for audio capture"""

    @staticmethod
    def is_pipewire_running():
        """Check if PipeWire is running"""
        try:
            result = subprocess.run(['pw-cli', 'list-objects'],
                                  capture_output=True,
                                  timeout=2)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    @staticmethod
    def list_nodes():
        """List all PipeWire nodes"""
        try:
            result = subprocess.run(['pw-dump', '--no-colors'],
                                  capture_output=True,
                                  text=True,
                                  timeout=5)
            if result.returncode == 0:
                nodes = json.loads(result.stdout)
                return nodes
        except Exception as e:
            logger.warning(f"Could not list PipeWire nodes: {e}")
        return None

    @staticmethod
    def find_audio_sources():
        """Find available audio sources in PipeWire"""
        sources = {
            'microphone': None,
            'system_audio': None
        }

        try:
            nodes = PipeWireManager.list_nodes()
            if nodes:
                for node in nodes:
                    if not isinstance(node, dict):
                        continue

                    props = node.get('properties', {})
                    name = props.get('node.name', '').lower()
                    desc = props.get('node.description', '').lower()
                    class_type = props.get('node.class', '').lower()

                    # Find microphone
                    if 'input' in class_type or 'mic' in name or 'mic' in desc:
                        sources['microphone'] = node

                    # Find system audio (monitor)
                    if 'output' in class_type and 'monitor' in name:
                        sources['system_audio'] = node

        except Exception as e:
            logger.warning(f"Error finding PipeWire sources: {e}")

        return sources
