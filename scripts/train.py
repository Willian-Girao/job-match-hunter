from job_match_hunter.training import (
    build_dataset,
    check_tokenized_dataset,
    LABELS_LIST,
    LABEL2ID,
    ID2LABEL,
    DATASET_SEED,
    TRAINING_SEED,
    compute_metrics
)
from transformers import (
    AutoTokenizer,
    BertConfig,
    DataCollatorForTokenClassification,
    AutoModelForTokenClassification,
    Trainer,
    TrainingArguments,
    EarlyStoppingCallback,
    set_seed
)
from peft import (
    LoraConfig,
    TaskType,
    get_peft_model
)
import torch
import pandas as pd
from datasets import DatasetDict
import os
import math
from dotenv import load_dotenv
import wandb

load_dotenv()

device = "cuda" if torch.cuda.is_available() else "cpu"

print(f"> Using device: {device}")

checkpoint = "prajjwal1/bert-tiny"

print(f"> Using checkpoint: {checkpoint}")

print(f"> WANDB_API_KEY available: {bool(os.getenv('WANDB_API_KEY'))}")

wandb.login()

config = BertConfig.from_pretrained(checkpoint)
tokenizer = AutoTokenizer.from_pretrained(checkpoint, config=config)

batch_size = 1

if not os.path.exists(f"./data/requirement-extraction/{checkpoint.replace('/', '-')}"):

    # 1. Retrieve data from the database (mocked here as a pandas DataFrame).

    mock_data = pd.DataFrame({
        "job_listing": [
            "Experience in all is not required, but a strong willingness to learn is essential.",
            "We seek a Wireless Algorithm Engineer with a strong background in AI research to join the Huawei R&D Wireless Algorithm Lab in Stockholm.",
            "This is a job listing without any specific requirements.",
            "Another job listing with multiple requirements: experience in Python, knowledge of machine learning, and familiarity with cloud platforms."
        ],
        "requirements": [
            ["a strong willingness to learn is essential"],
            ["background in AI research"],
            ["specific requirements"],
            ["experience in Python", "knowledge of machine learning", "familiarity with cloud platforms"]
        ],
    })

    print(mock_data)

    # 2. Create a DatasetDict from the retrieved data.

    dataset = build_dataset(
        data=mock_data,
        tokenizer=tokenizer
    )

    print(dataset)

    # check the tokenized dataset for correctness.
    check_tokenized_dataset(
        tokenized_dataset=dataset,
        tokenizer=tokenizer,
        idx=3
    )

    # 3. Split the dataset into training, validation, and test sets.

    train_testval = dataset.train_test_split(test_size=0.5, shuffle=True, seed=DATASET_SEED)
    test_val = train_testval["test"].train_test_split(test_size=0.5, shuffle=True, seed=DATASET_SEED)

    train_test_val_dataset = DatasetDict({
        'train': train_testval['train'],
        'test': test_val['test'],
        'validation': test_val['train']}
    )

    print(train_test_val_dataset)

    train_test_val_dataset.save_to_disk(
        f"./data/requirement-extraction/{checkpoint.replace('/', '-')}"
    )
else:
    print(f"> Loading dataset from disk: ./data/requirement-extraction/{checkpoint.replace('/', '-')}")
    train_test_val_dataset = DatasetDict.load_from_disk(
        f"./data/requirement-extraction/{checkpoint.replace('/', '-')}"
    )

# 4. Configure training settings.

steps_per_epoch = math.ceil(
    len(train_test_val_dataset["train"]) / batch_size
)

data_collator = DataCollatorForTokenClassification(tokenizer=tokenizer)

config.num_labels = len(LABELS_LIST)
config.label2id = LABEL2ID
config.id2label = ID2LABEL
config.dtype=torch.float16
config.device_map=device

set_seed(TRAINING_SEED) # for reproducible behavior to set the seed in `random`, `numpy`, ` torch`, and `transformers`.

model = AutoModelForTokenClassification.from_pretrained(checkpoint, config=config, use_kernels=False)

peft_config = LoraConfig(
    r=6,
    lora_alpha=8,
    lora_dropout=0.05,
    bias="none",
    target_modules=["query", "value"],  # for BERT models
    task_type=TaskType.TOKEN_CLS,
    modules_to_save=["classifier"],  # for a standard BertForTokenClassification head
)

model = get_peft_model(model, peft_config)

# initialize Weights & Biases for experiment tracking.
wandb.init(project=f"{checkpoint.replace('/', '-')}-fine-tuning", name=f"{checkpoint.replace('/', '-')}-lora-001")

training_args = TrainingArguments(
    output_dir=f"./outputs/requirement-extraction/{checkpoint.replace('/', '-')}-lora-001",
    num_train_epochs=1000,
    learning_rate=5e-5,
    logging_strategy="steps",
    logging_steps=10 * steps_per_epoch, # log every 10 epochs
    save_total_limit=1, # maximum number of checkpoints retained on disk during training.
    eval_strategy="steps",
    eval_steps=10 * steps_per_epoch, # evaluate every 10 epochs
    disable_tqdm=False,
    dataloader_pin_memory=device != "cpu",
    lr_scheduler_type="cosine", # try `cosine` (popular for LLM fine-tuning) or `linear` (good general default) for better performance.
    metric_for_best_model="eval_loss",
    greater_is_better=False, # lower eval_loss means a better checkpoint.
    load_best_model_at_end=True, # saves the best model at the end of training based on eval_loss.
    per_device_train_batch_size=batch_size,
    seed=TRAINING_SEED, # model initialization, dropout and general training randomness.
    data_seed=DATASET_SEED, # controls the randomness of data sampling during training.
    report_to="wandb",  # send logs to Weights & Biases
)

# 5. Train the model.

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_test_val_dataset["train"],
    eval_dataset=train_test_val_dataset["validation"],
    processing_class=tokenizer,
    data_collator=data_collator,
    compute_metrics=compute_metrics,
    callbacks=[
        EarlyStoppingCallback(
            early_stopping_patience=10
        )
    ],
)

trainer.train()
trainer.save_model()

# 6. Evaluate the model on the test set.

predictions = trainer.predict(train_test_val_dataset["validation"])
print(predictions.metrics)