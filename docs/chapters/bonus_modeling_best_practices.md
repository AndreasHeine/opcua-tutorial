# Bonus Chapter - OPC UA Modelling Best Practices

*Bonus after Parts 5–6 · example: `examples/bonus_modeling_best_practices.py` · tests:
`tests/unit/test_modeling.py`, `tests/integration/test_modeling.py`*

> Source: **OPC-11030, UA Modelling Best Practices**, Version 1.03.04, published 2026-11-17.  
> SPDX-FileCopyrightText: Copyright (C) 2026 OPC Federation AISBL  
> SPDX-License-Identifier: LicenseRef-OPC-Specification-1.15  
> License: https://opcfoundation.org/license/specifications/1.15/

This bonus chapter summarizes and operationalizes selected recommendations. It is not a copy of
OPC-11030 and not a formal specification. Where the whitepaper says “recommended”, the toolkit
reports a recommendation rather than pretending the server protocol forbids it.

## 1. Why modelling is a public contract

**Learning goal:** Make names, inheritance, DataTypes and version changes understandable to clients
that were not written with the current server implementation in mind.

Chapter 16 taught how to author a type. Part 6 taught how a client reads and compares types. OPC-11030
adds the review question: will this model remain readable and compatible after the next version?

## 2. Naming conventions as navigation design

BrowseNames are path segments. OPC-11030 recommends PascalCase, limited characters and a Namespace
matching the defining Node unless a specific model rule says otherwise. TypeDefinition name patterns
are:

| Node/model kind | Recommendation |
| --- | --- |
| ObjectType | suffix `Type` |
| VariableType | suffix `Type`, or `VariableType` when ambiguous |
| Structured DataType | suffix `DataType` |
| Enumeration / simple DataType | no suffix; optional `Enum` for enumerations |
| ReferenceType | relationship verb/name, without `Type`; asymmetric inverse name |
| Structure fields / enum members / Method arguments | PascalCase and unique |

The toolkit's `review_browse_name` reports these as recommendations. It also flags case-only
ambiguities in separate design review: `Id` and `ID` should not be used as the only distinction,
because servers are allowed to handle BrowseNames case-insensitively.

## 3. Compatibility is a versioning rule, not only a code review

A Node published in a Namespace is part of a client contract. Selected compatibility rules:

- do not add mandatory InstanceDeclarations to an existing type; add them to a subtype or profile;
- optional additions are compatible and can later be required by a profile;
- do not remove published Nodes;
- do not change Variable DataType, ValueRank or ArrayDimensions;
- do not add/remove Structure or Union fields;
- do not change Enumeration/OptionSet interpretation in the same model version;
- do not change Method signatures; use a new Method BrowseName;
- use a new Namespace for an intentional breaking model version.

`review_type_evolution` and `review_method_evolution` turn these into explicit findings. They are
review aids, not a replacement for the complete OPC-11030 analysis or a UANodeSet validator.

## 4. Model a purpose, not a hierarchy for its own sake

OPC-11030 favors shallow, single-aspect type hierarchies. Use inheritance to refine the primary
characteristic. Use Interfaces or AddIns for cross-cutting aspects and composition when one Object
can have several independent capabilities.

For data granularity, compare these questions before choosing a representation:

- Do generic clients need individual browsable fields?
- Does the value require transactional read/write as one unit?
- Must clients subscribe to changes?
- Does the server need to calculate or validate the result through a Method?
- Is the information an incident that is better represented as an Event?

Use a VariableType only when the same Variable semantics/structure is reused. Use a Property for
metadata that describes its parent; use a DataVariable when the value may need its own substructure,
references or future vendor extension.

## 5. Run and verify

```console
uv run python examples/bonus_modeling_best_practices.py
```

The example contrasts valid and weak BrowseNames. In UaExpert or Prosys, browse one authored type,
compare its BrowsePath spelling with the source model, and verify that the Method signature and
DataType declarations are visible independently of this review code.

## 6. Common mistakes and exercise

| Mistake | Effect | OPC-11030 direction |
| --- | --- | --- |
| `pump_status` or `ID`/`Id` distinctions | inconsistent paths and weak code generation | PascalCase and case-insensitive uniqueness |
| Deep multi-purpose hierarchy | unrelated aspects force awkward subtyping | composition, Interfaces or AddIns |
| New mandatory field in existing type | old servers violate new client assumptions | subtype or profile |
| “Optional” extra Method argument | Method signature changes anyway | define a new Method/BrowseName |
| Structure for tiny, generic data | avoidable decoding complexity | use the least complex suitable DataType |

**Exercise:** Review the Chapter 16 `PumpType`, then propose one compatible optional addition and one
breaking candidate. Run `review_type_evolution` against a revised report and require the optional
addition to pass while the mandatory/broken candidates produce findings.

## 7. What's next

Use these recommendations when creating a CompanionRequirement profile in Part 6. The model should
be both implementable today and reviewable by a client released before the next version.
