from job_match_hunter.training.dataset import build_dataset, check_tokenized_dataset
import pandas as pd
from transformers import AutoTokenizer, BertConfig
from datasets import DatasetDict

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

checkpoint = "prajjwal1/bert-tiny"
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
    idx=0
)

# 3. Split the dataset into training, validation, and test sets.

train_testval = dataset.train_test_split(test_size=0.5, shuffle=True)
test_val = train_testval["test"].train_test_split(test_size=0.5, shuffle=True)

train_test_val_dataset = DatasetDict({
    'train': train_testval['train'],
    'test': test_val['test'],
    'valid': test_val['train']}
)

print(train_test_val_dataset)