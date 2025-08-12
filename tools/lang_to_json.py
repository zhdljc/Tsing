import json

def convert_lang_to_json(input_file, output_file, modid):
    result = {}
    with open(input_file, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                new_key = f"{key.split('.')[0]}.{modid}.{'.'.join(key.split('.')[1:])}"
                result[new_key] = value.strip()

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

import os
for i in os.listdir():
    convert_lang_to_json(i, i.split('.')[0]+".json", 'modid')