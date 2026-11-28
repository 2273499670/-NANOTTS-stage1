from training.alignment.convert_duration import _allocate_frames, _timeline
from training.preprocessing.split_dataset import split
from training.preprocessing.import_aishell3 import _parse_word_pronunciations


def test_importer_preserves_corpus_pronunciation_and_ignores_speaker_column():
    pairs, tokens = _parse_word_pronunciations(["SSB0001", "滁", "chu1", "玩儿", "wanr2", "点儿", "dianr3"])
    assert [row["text"] for row in pairs] == ["滁", "玩儿", "点儿"]
    assert tokens == ["chu1", "wanr2", "dianr3"]


def test_duration_allocation_sums_exactly_to_mel_frames():
    timeline = _timeline([(0.0, 0.5, "a"), (0.5, 1.0, "b")], 1.0)
    phones = _allocate_frames(timeline, fps=10.0, mel_frames=10)
    assert [row["frames"] for row in phones] == [5, 5]
    assert sum(row["frames"] for row in phones) == 10


def test_split_keeps_speakers_and_normalized_text_disjoint():
    manifest = []
    for speaker_index in range(18):
        speaker = f"spk{speaker_index:02d}"
        for item_index in range(8):
            manifest.append({
                "id": f"{speaker}_{item_index}",
                "speaker": speaker,
                "text": f"unique phrase {speaker_index} {item_index}",
                "duration": 3.0,
            })
    result = split(
        manifest, seed=2026, n_train=14, n_val=2, n_test=2,
        seen_val_ratio=0.1, unseen_text_ratio=0.1,
    )
    assert sum(value == "train" for value in result["speaker"].values()) == 14
    assert sum(value == "val" for value in result["speaker"].values()) == 2
    assert sum(value == "test" for value in result["speaker"].values()) == 2
    assert result["text_overlap_with_train"] == {"seenval": 0, "unseen_text": 0}
    assert not (set(result["speakers_by_split"]["train"]) & set(result["speakers_by_split"]["val"]))
    assert not (set(result["speakers_by_split"]["train"]) & set(result["speakers_by_split"]["test"]))
