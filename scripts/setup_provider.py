#!/usr/bin/env python3
"""
Interactive setup for JARVIS AI providers.
Run: python scripts/setup_provider.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

PROVIDERS = {
    '1': {
        'name': 'groq',
        'label': 'Groq (recommended free tier)',
        'env': 'GROQ_API_KEY',
        'model': 'llama-3.1-70b-versatile',
        'signup': 'https://console.groq.com',
        'notes': '14,400 requests/day, very fast',
    },
    '2': {
        'name': 'gemini',
        'label': 'Google AI Studio',
        'env': 'GOOGLE_API_KEY',
        'model': 'gemini-1.5-flash',
        'signup': 'https://aistudio.google.com',
        'notes': '1,500 requests/day, 1M tokens/min',
    },
    '3': {
        'name': 'openrouter',
        'label': 'OpenRouter',
        'env': 'OPENROUTER_API_KEY',
        'model': 'meta-llama/llama-3.1-8b-instruct:free',
        'signup': 'https://openrouter.ai',
        'notes': '100+ models, many free',
    },
    '4': {
        'name': 'together',
        'label': 'Together.ai',
        'env': 'TOGETHER_API_KEY',
        'model': 'meta-llama/Meta-Llama-3.1-8B-Instruct-Turbo',
        'signup': 'https://api.together.xyz',
        'notes': '$1 free credit (~10M tokens)',
    },
    '5': {
        'name': 'deepinfra',
        'label': 'DeepInfra',
        'env': 'DEEPINFRA_API_KEY',
        'model': 'meta-llama/Meta-Llama-3.1-8B-Instruct',
        'signup': 'https://deepinfra.com',
        'notes': '$1 free credit',
    },
    '6': {
        'name': 'nvidia',
        'label': 'NVIDIA NIM',
        'env': 'NVIDIA_API_KEY',
        'model': 'meta/llama-3.1-8b-instruct',
        'signup': 'https://build.nvidia.com',
        'notes': 'Free tier available',
    },
    '7': {
        'name': 'cerebras',
        'label': 'Cerebras',
        'env': 'CEREBRAS_API_KEY',
        'model': 'llama-3.1-70b',
        'signup': 'https://cerebras.ai',
        'notes': 'Free fast inference',
    },
    '8': {
        'name': 'huggingface',
        'label': 'Hugging Face',
        'env': 'HF_API_KEY',
        'model': 'meta-llama/Meta-Llama-3.1-8B-Instruct',
        'signup': 'https://hf.co/settings/tokens',
        'notes': '30k requests/month',
    },
    '9': {
        'name': 'ollama',
        'label': 'Ollama (local, no API key)',
        'env': None,
        'model': 'llama3.1:8b',
        'signup': 'https://ollama.ai',
        'notes': 'Runs on your PC, fully offline',
    },
}


def main():
    print("\n" + "=" * 60)
    print("  JARVIS AI Provider Setup")
    print("=" * 60 + "\n")

    for key, p in PROVIDERS.items():
        print(f"  [{key}] {p['label']}")
        print(f"      {p['notes']} → {p['signup']}\n")

    choice = input("Choose provider [1-9] (default 1 = Groq): ").strip() or '1'
    if choice not in PROVIDERS:
        print("Invalid choice.")
        sys.exit(1)

    provider = PROVIDERS[choice]
    project_root = Path(__file__).parent.parent
    env_path = project_root / '.env'
    local_yaml = project_root / 'config' / 'local.yaml'

    # Update or create .env
    env_lines = []
    if env_path.exists():
        env_lines = env_path.read_text(encoding='utf-8').splitlines()

    if provider['env']:
        api_key = input(f"\nPaste your {provider['env']} (from {provider['signup']}): ").strip()
        if not api_key:
            print("No API key provided. Add it to .env manually.")
        else:
            key_found = False
            new_lines = []
            for line in env_lines:
                if line.startswith(f"{provider['env']}="):
                    new_lines.append(f"{provider['env']}={api_key}")
                    key_found = True
                else:
                    new_lines.append(line)
            if not key_found:
                new_lines.append(f"{provider['env']}={api_key}")
            env_path.write_text('\n'.join(new_lines) + '\n', encoding='utf-8')
            print(f"Saved {provider['env']} to .env")

    # Update local.yaml provider + model
    if local_yaml.exists():
        content = local_yaml.read_text(encoding='utf-8')
        import re
        content = re.sub(r'provider:\s*["\']?\w+["\']?', f'provider: "{provider["name"]}"', content)
        content = re.sub(r'model:\s*["\']?[^"\'\n]+["\']?', f'model: "{provider["model"]}"', content)
        local_yaml.write_text(content, encoding='utf-8')
        print(f"Updated config/local.yaml → provider: {provider['name']}, model: {provider['model']}")
    else:
        example = project_root / 'config' / 'local.yaml.example'
        if example.exists():
            import shutil
            shutil.copy(example, local_yaml)
            content = local_yaml.read_text(encoding='utf-8')
            import re
            content = re.sub(r'provider:\s*["\']?\w+["\']?', f'provider: "{provider["name"]}"', content)
            content = re.sub(r'model:\s*["\']?[^"\'\n]+["\']?', f'model: "{provider["model"]}"', content)
            local_yaml.write_text(content, encoding='utf-8')
            print(f"Created config/local.yaml from example")

    print("\n" + "=" * 60)
    print("  Setup complete! Run JARVIS:")
    print("=" * 60)
    print("  python main.py --mode text          # type commands")
    print("  python main.py --mode voice         # say 'jarvis' then speak")
    print('  python main.py --mode single -c "open chrome"')
    print()


if __name__ == '__main__':
    main()
