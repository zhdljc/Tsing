import json
import os
from transformers import pipeline
from concurrent.futures import ThreadPoolExecutor
os.environ["HTTP_PROXY"] = "http://hf-mirror.com"
os.environ["HTTPS_PROXY"] = "https://hf-mirror.com"

# Configuration
MOD_ID = "knapm"
SOURCE_FILE = "en_us.json"
MODEL_MAPPING = {
    "zh_cn": "Helsinki-NLP/opus-mt-en-zh",
    # "fr_fr": "Helsinki-NLP/opus-mt-en-fr", Translated
    "es_es": "Helsinki-NLP/opus-mt-en-es",
    # "de_de": "Helsinki-NLP/opus-mt-en-de", Translated
    # "ja_jp": "Helsinki-NLP/opus-mt-en-ja" X
}
CACHE_DIR = "./model_cache"

class LocalTranslator:
    def __init__(self):
        self.models = {}
        self.load_models()

    def load_models(self):
        print("Loading translation models...")
        for lang, model_name in MODEL_MAPPING.items():
            try:
                print(f"Loading {model_name} for {lang}...")
                translator = pipeline("translation",
                                      model=model_name,
                                      tokenizer=model_name,
                                      device="cpu",
                                      cache_dir=CACHE_DIR)
                self.models[lang] = translator
            except Exception as e:
                print(f"Failed to load {model_name}: {str(e)}")

    def translate_text(self, text, target_lang):
        if not text or any(c in text for c in ['§', '%']):
            return text

        if target_lang not in self.models:
            return text

        try:
            result = self.models[target_lang](text, max_length=512)
            translated = result[0]['translation_text']

            # Post-processing for Minecraft terms
            if target_lang == "zh_cn":
                translated = translated.replace("item", "物品").replace("block", "方块")
            return translated
        except Exception as e:
            print(f"Translation failed: {str(e)}")
            return text

def load_source():
    with open(SOURCE_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def generate_files(source_data, translator):
    output_dir = os.path.join("src", "main", "resources", "assets", MOD_ID, "lang")
    os.makedirs(output_dir, exist_ok=True)

    # Save original English file
    with open(os.path.join(output_dir, "en_us.json"), 'w', encoding='utf-8') as f:
        json.dump(source_data, f, ensure_ascii=False, indent=2)

    # Translate for each target language
    for lang in MODEL_MAPPING.keys():
        print(f"\nTranslating to {lang}...")
        translated = {}

        with ThreadPoolExecutor() as executor:
            futures = {
                executor.submit(translator.translate_text, text, lang): key
                for key, text in source_data.items()
            }

            for future in futures:
                key = futures[future]
                try:
                    translated[key] = future.result()
                except Exception as e:
                    print(f"Error translating {key}: {str(e)}")
                    translated[key] = source_data[key]

        # Save translated file
        output_file = os.path.join(output_dir, f"{lang}.json")
        # output_file = os.path.join('lang', f"{lang}.json")
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(translated, f, ensure_ascii=False, indent=2)
        print(f"Saved: {output_file}")

if __name__ == "__main__":
    print("Initializing translator...")
    translator = LocalTranslator()

    print("Loading source file...")
    data = load_source()

    print("Starting translation...")
    generate_files(data, translator)

    print("\nTranslation completed!")