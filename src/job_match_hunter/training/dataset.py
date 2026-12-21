from datasets import Dataset, DatasetDict, Features, Sequence, Value
from job_match_hunter.annotation import (
    get_requirements_spans
)
import pandas as pd
from transformers import AutoTokenizer

LABELS_LIST = ["O", "B-REQ", "I-REQ"]
LABEL2ID = {label: i for i, label in enumerate(LABELS_LIST)}
ID2LABEL = {i: label for label, i in LABEL2ID.items()}
DATASET_SEED = 0

def _create_dataset_dict(data: pd.DataFrame = None) -> DatasetDict:
    """
    Creates a DatasetDict from the provided DataFrame.

    Args:
        data: A pandas DataFrame containing the data.

    Returns:
        A DatasetDict containing the processed data.
    """
    features = Features({
        "idx": Value("int32"),
        "text": Value("string"),
        "requirements_spans": Sequence(Sequence(Value("int32"))),
    })

    idxs = []
    texts = []
    requirements_spans = []
    for idx, row in data.iterrows():
        idxs.append(idx)
        texts.append(row["job_listing"])
        requirements_spans.append(
            get_requirements_spans(row["job_listing"], row["requirements"])
        )

    raw_dataset = Dataset.from_dict(
        {
            "idx": idxs,
            "text": texts,
            "requirements_spans": requirements_spans,
        },
        features=features,
    )

    return raw_dataset

def _tokenize_and_align_labels(examples, tokenizer):
    """
    Tokenizes the input text and aligns the labels with the tokenized output.

    Args:
        examples: A batch of examples from the dataset.
        tokenizer: The tokenizer to use.

    Returns:
        A dictionary containing the tokenized input and aligned labels. 
    """
    tokenized = tokenizer(
        examples["text"],
        return_offsets_mapping=True,
        truncation=True
    )

    batch_labels = []

    for offsets, req_spans in zip(
        # gives each token’s start and end character positions in the original text.
        tokenized["offset_mapping"],
        # gives start and end indices of req. substrings in the original text.
        examples["requirements_spans"]
    ):
        # O for ordinary tokens; -100 for special tokens.
        # -100  for special tokens so they’re ignored by the PyTorch loss function (see CrossEntropyLoss).
        labels = [
            -100 if token_start == token_end else LABEL2ID["O"]
            for token_start, token_end in offsets
        ]

        for span_start, span_end in req_spans:
            first_token_in_span = True
            
            for i, (token_start, token_end) in enumerate(offsets):
                # Skip special tokens, whose offsets are empty.
                if token_start == token_end:
                    continue

                # `True` if the token is inside the character index spam of a requirement
                overlaps = token_start < span_end and token_end > span_start

                if overlaps:
                    if first_token_in_span:
                        labels[i] = LABEL2ID["B-REQ"]
                        first_token_in_span = False
                    else:
                        labels[i] = LABEL2ID["I-REQ"]

        batch_labels.append(labels)

    tokenized.pop("offset_mapping")
    tokenized["labels"] = batch_labels

    return tokenized

def build_dataset(data: pd.DataFrame = None, tokenizer: AutoTokenizer = None) -> DatasetDict:
    """Builds a DatasetDict from the provided DataFrame and tokenizes it.
    """
    raw_dataset = _create_dataset_dict(
        data=data
    )

    tokenized_dataset = raw_dataset.map(
        _tokenize_and_align_labels,
        batched=True,
        remove_columns=raw_dataset.column_names,
        fn_kwargs={"tokenizer": tokenizer}
    )

    return tokenized_dataset

def check_tokenized_dataset(tokenized_dataset: DatasetDict, tokenizer: AutoTokenizer = None, idx: int = 0) -> None:
    """Checks the tokenized dataset for correctness.
    """
    tokens = tokenizer.convert_ids_to_tokens(tokenized_dataset[idx]["input_ids"])

    words = tokens
    labels = tokenized_dataset[idx]["labels"]
    line1 = ""
    line2 = ""
    for word, label in zip(words, labels):
        full_label = str(label)
        max_length = max(len(word), len(full_label))
        line1 += word + " " * (max_length - len(word) + 1)
        line2 += full_label + " " * (max_length - len(full_label) + 1)

    print(line1)
    print(line2, "\n")

    print("Lengths of input_ids, token_type_ids, attention_mask, and labels:")
    print(
        len(tokenized_dataset[idx]["input_ids"]),
        len(tokenized_dataset[idx]["token_type_ids"]),
        len(tokenized_dataset[idx]["attention_mask"]),
        len(tokenized_dataset[idx]["labels"])
    )