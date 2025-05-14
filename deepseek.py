from transformers import AutoTokenizer, AutoConfig
from transformers.models.deepseek_v3.modeling_deepseek_v3 import DeepseekV3ForCausalLM
from accelerate import init_empty_weights
from contextlib import nullcontext
import torch
import torch.amp.autocast_mode

model_id = "deepseek-ai/deepseek-v3-base"
model_dir = "/Users/reed/workspace/torchseek/deekseek-v3-base-dev"

tokenizer = AutoTokenizer.from_pretrained(model_id, cache_dir=model_dir)

config = AutoConfig.from_pretrained(model_id, cache_dir=model_dir)
config.hidden_size = 128
config.num_attention_heads = 4
config.num_hidden_layers = 1
config.intermediate_size = 128
config.num_key_value_heads = 4
# If FP8 logic kicks in on CPU device it will crash
config.quantization_config = {}

model = DeepseekV3ForCausalLM(config)

for param in model.parameters():
    param.data.zero_()

for name, buf in model.named_buffers():
    buf.data.zero_()

input_ids = torch.randint(0, config.vocab_size, (1, 8))
attention_mask = torch.ones_like(input_ids, device="cpu")

with torch.no_grad():
    output = model(input_ids=input_ids, attention_mask=attention_mask)

print(output.logits.shape)