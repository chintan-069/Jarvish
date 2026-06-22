from pathlib import Path
from core.config import config
from modules.ai_brain import AIBrain

output_file = Path(__file__).parent / 'verify_env_output.txt'

def write(msg):
    output_file.write_text(msg + '\n', encoding='utf-8')

try:
    write(f'PWD={Path.cwd()}')
    write(f'AiProvider={config.get("ai.provider")}')
    write(f'KeyConfig={config.get("ai.openai.api_key")[:10]}...')
    write(f'EnvKey={Path(".").absolute()}')
    write('INIT_BEGIN')
    brain = AIBrain()
    write(f'Client={type(brain.client).__name__}')
    write('INIT_OK')
except Exception as e:
    write(f'ERROR: {e}')
