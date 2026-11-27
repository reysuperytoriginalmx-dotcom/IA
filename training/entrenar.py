from unsloth import FastLanguageModel
import torch
from trl import SFTTrainer, SFTConfig
from datasets import load_dataset

max_seq_length = 1024

print("Descargando/cargando modelo base...")
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name="unsloth/Qwen2.5-3B-Instruct-bnb-4bit",
    max_seq_length=max_seq_length,
    load_in_4bit=True,
)

model = FastLanguageModel.get_peft_model(
    model,
    r=16,
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                    "gate_proj", "up_proj", "down_proj"],
    lora_alpha=16,
    lora_dropout=0,
    bias="none",
    use_gradient_checkpointing="unsloth",
    random_state=3407,
)

print("Cargando dataset...")
dataset = load_dataset("json", data_files="dataset_reportes.jsonl", split="train")
print(f"Fragmentos: {len(dataset)}")

trainer = SFTTrainer(
    model=model,
    train_dataset=dataset,
    tokenizer=tokenizer,
    dataset_text_field="text",
    args=SFTConfig(
        max_seq_length=max_seq_length,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=8,
        warmup_steps=10,
        num_train_epochs=3,
        learning_rate=2e-4,
        logging_steps=5,
        output_dir="outputs",
        optim="adamw_8bit",
        seed=3407,
        dataset_num_proc=1,
    ),
)

print("Entrenando...")
trainer.train()

print("Guardando adaptador entrenado...")
model.save_pretrained("lora_model_reportes")
tokenizer.save_pretrained("lora_model_reportes")

print("Exportando a GGUF para Ollama...")
model.save_pretrained_gguf("jarvis_gguf_reportes", tokenizer, quantization_method="q4_k_m")

print("LISTO. Modelo en C:\\JarvisIA\\training\\jarvis_gguf")

