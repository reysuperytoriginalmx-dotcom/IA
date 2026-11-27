from unsloth import FastLanguageModel

print("Cargando adaptador ya entrenado...")
model, tokenizer = FastLanguageModel.from_pretrained(
    model_name="lora_model",
    max_seq_length=1024,
    load_in_4bit=True,
)

print("Exportando a GGUF para Ollama...")
model.save_pretrained_gguf("jarvis_gguf", tokenizer, quantization_method="q4_k_m")

print("LISTO. Modelo en C:\\JarvisIA\\training\\jarvis_gguf")
