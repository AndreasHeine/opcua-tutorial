"""Learning metadata keeps every runnable chapter's mode explicit."""

from pathlib import Path

from opcua_toolkit.example_metadata import ExampleMode, all_example_contracts, read_example_contract


def test_every_numbered_example_has_an_executable_learning_contract() -> None:
    root = Path(__file__).parents[2] / "examples"
    contracts = all_example_contracts(root)
    bonus = root / "bonus_modeling_best_practices.py"
    assert len(contracts) == 28
    bonus_contract = read_example_contract(bonus)
    assert bonus_contract.modes == (ExampleMode.OFFLINE,)
    by_chapter = {int(contract.path.stem[2:4]): contract for contract in contracts}
    assert by_chapter[4].modes == (ExampleMode.DEMO, ExampleMode.ENDPOINT)
    assert by_chapter[18].modes == (ExampleMode.OWNED_SERVER,)
    assert by_chapter[27].modes == (ExampleMode.OFFLINE,)
    assert all(contract.learning_goal and contract.invocation for contract in contracts)
