# Chapter 21 - Information model inheritance and overlap

*Part 6 · status: built and tested · tests: `tests/unit/test_companion.py`,
`tests/integration/test_companion.py`*

## 1. Browse the model as two contracts

**Learning goal:** Compare two expanded type reports as semantic contracts and detect overlap that
a successful browse alone would hide.

A companion specification extends OPC UA by publishing TypeDefinitionNodes and
InstanceDeclarations. A server is allowed to expose more than one semantic model on the same
Object hierarchy: a companion `PumpType` and a vendor-specific extension, for example. A client
that treats the first discovered type as the whole contract silently loses the second.

Chapter 16's `AddressSpaceReader` already expands inherited declarations and records
`inherited_from`. Chapter 21 uses that expanded `TypeReport` as input. This avoids comparing source
code or importing a vendor SDK: overlap is determined from the server's own model.

## 2. Four overlap classes

`analyze_type_overlap` compares declarations by case-sensitive BrowseName and produces one row
per unioned name:

- **identical**: same NodeKind, DataType, ValueRank and ModellingRule;
- **compatible**: same data contract, with one rule stricter than the other (for example,
  Optional plus Mandatory is retain-Mandatory);
- **conflict**: the same BrowseName claims different NodeKind, DataType or ValueRank, or rules have
  no safe reconciliation;
- **unique**: only one model declares the name.

A conflict is not automatically a bad server. It is a client-policy decision: browse paths can
still resolve, but the application cannot claim the two model meanings are interchangeable.
Report conflicts; do not silently choose by encounter order.

```python
comparison = analyze_type_overlap(companion_type, vendor_type)
if not comparison.compatible:
    for conflict in comparison.conflicts:
        log(conflict.reason)
```

## 3. Inheritance is visible, not copied

A subtype's report contains declarations inherited from its supertype and marks their source.
`PumpType` in the demo therefore overlaps with `MachineType.Temperature`, `Running` and
`AssetTag`; those rows are identical, while `Pressure` and other pump-specific parts are unique.

This same mechanism is used by companion specifications that subtype the OPC UA base types. It is
also why `DisplayName` and documentation text are excluded from conflict decisions: they are
human labels, while BrowseName, NodeKind, DataType, ValueRank and ModellingRule define the wire and
address-space contract.

## 4. Verify with a second client

In UaExpert or Prosys, browse from `BaseObjectType` to `MachineType` and `PumpType`. Confirm each
inherited component resolves through the same BrowseName and retains the supertype's DataType and
rule. Compare the rows with `analyze_type_overlap`; the analyzer must not “repair” a mismatch that
the address space does not repair.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Comparing only own declarations | inherited conflicts disappear | use the expanded `TypeReport` |
| Matching DisplayName or description | semantically different BrowseNames appear equal | compare BrowseName and wire contract |
| Selecting whichever type browses first | output depends on address-space order | report and resolve overlap explicitly |

**Exercise:** Change `PumpType.SetPoint` to a different DataType in a temporary test model and run
the overlap analysis against another model. Success means the report classifies it as a conflict,
not as a near match or a unique node.

## 6. What's next

Chapter 22 adds normative/optional evidence to each declaration. That profile determines which
conflicts or omissions are blocking, rather than hiding them behind a successful browse.
