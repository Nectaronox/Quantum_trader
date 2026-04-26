# Fine-Tuning Recipes

이 폴더는 실제 훈련 실행용 최소 레시피입니다. 기본 연구 파이프라인은 표준 라이브러리만으로 돌고, 여기는 별도 GPU 환경에서 실행합니다.

## 1. Dataset 생성

```powershell
cd C:\Quant_Trader
py scripts\11_make_finetune_dataset.py
```

출력:

```text
data\processed\finetune_sft_sample.jsonl
```

이 파일은 Hugging Face TRL의 conversational dataset 형식과 맞춘 `messages` JSONL입니다.

## 2. 5080 Local

역할:

- dataset validation
- 3B-8B instruct model QLoRA
- extraction/scenario schema 실험

권장:

```powershell
python training\trl_sft_lora.py --model Qwen/Qwen2.5-7B-Instruct --dataset data\processed\finetune_sft_sample.jsonl --output models\qt-copilot-7b-lora --load-in-4bit
```

## 3. 4090 Remote

역할:

- 7B-14B QLoRA 주력 실험
- longer context
- batch eval

권장:

```powershell
python training\trl_sft_lora.py --model Qwen/Qwen2.5-14B-Instruct --dataset data\processed\finetune_sft_sample.jsonl --output models\qt-copilot-14b-lora --load-in-4bit --max-seq-length 4096
```

## 4. 3x H100 Remote

역할:

- 32B-70B adapter
- distributed training
- 대량 evidence labeling

권장:

```powershell
accelerate launch training\trl_sft_lora.py --model Qwen/Qwen2.5-32B-Instruct --dataset data\processed\finetune_sft_sample.jsonl --output models\qt-copilot-32b-lora --load-in-4bit --max-seq-length 8192
```

## 중요한 기준

- direct return prediction보다 extraction/scenario/risk flag를 먼저 학습합니다.
- train/eval split은 시간순으로 나눕니다.
- 모델이 source URL 없이 단정하면 실패로 채점합니다.
- live order는 모델이 아니라 `paper.py`의 risk gate가 통과시킵니다.
