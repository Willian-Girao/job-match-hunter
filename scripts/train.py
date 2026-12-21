from job_match_hunter.training import (
    build_dataset,
    check_tokenized_dataset,
    LABELS_LIST,
    LABEL2ID,
    ID2LABEL,
    DATASET_SEED,
    compute_metrics
)
from transformers import (
    AutoTokenizer,
    BertConfig,
    DataCollatorForTokenClassification,
    AutoModelForTokenClassification,
    Trainer,
    TrainingArguments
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

device = "cuda" if torch.cuda.is_available() else "cpu"

print(f"Using device: {device}")

checkpoint = "prajjwal1/bert-tiny"

print(f"Using checkpoint: {checkpoint}")

if not os.path.exists(f"./data/requirement-extraction/{checkpoint.split('/')[-1]}"):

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

    config = BertConfig.from_pretrained(checkpoint)
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, config=config)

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
        f"./data/requirement-extraction/{checkpoint.split('/')[-1]}"
    )
else:
    train_test_val_dataset = DatasetDict.load_from_disk(
        f"./data/requirement-extraction/{checkpoint.split('/')[-1]}"
    )

# 4. Configure training settings.

data_collator = DataCollatorForTokenClassification(tokenizer=tokenizer)

config.num_labels = len(LABELS_LIST)
config.label2id = LABEL2ID
config.id2label = ID2LABEL
config.dtype=torch.float16
config.device_map=device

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

training_args = TrainingArguments(
    output_dir=f"./outputs/requirement-extraction/{checkpoint.split('/')[-1]}-lora-001",
    max_steps=2000,
    per_device_train_batch_size=1,
    learning_rate=5e-5,
    logging_strategy="steps",
    logging_steps=500,
    save_steps=1000,
    eval_strategy="steps",
    eval_steps=500,
    disable_tqdm=False,
    dataloader_pin_memory=device != "cpu",
    lr_scheduler_type="cosine"
)

# 5. Train the model.

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_test_val_dataset["train"],
    eval_dataset=train_test_val_dataset["validation"],
    processing_class=tokenizer,
    data_collator=data_collator,
    compute_metrics=compute_metrics
)

trainer.train()

# 6. Evaluate the model on the test set.

predictions = trainer.predict(train_test_val_dataset["test"])
print(predictions.metrics)