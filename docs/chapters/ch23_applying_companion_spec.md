# Chapter 23 - Applying a companion specification

*Part 6 · status: built and tested · example: `examples/ch23_applying_companion_spec.py` · tests:
`tests/unit/test_companion_authoring.py`, `tests/integration/test_companion_authoring.py`*

## 1. A profile is provenance, not a list of names

**Learning goal:** Convert only complete, applicable requirements into nodes, then prove that the
server holds the authored contract rather than trusting the request.

`build_companion_model` accepts `CompanionRequirement` rows from Chapter 22 and refuses to turn
them into writes when the source clause or DataType is missing. Conditional and Informative rows
are refused until a human or verified NodeSet generator resolves whether they apply. This avoids a
subtle production error: a figure or optional explanatory node becoming mandatory merely because
an implementation used it as a convenient spec table.

The resulting `CompanionModel` carries each source, but authoring uses the ordinary Chapter 16
`ObjectTypeSpec` / `ComponentSpec` vocabulary. No second, profile-specific node creation path is
allowed to bypass type-level validation.

## 2. What this chapter may author

This tutorial supports complete Variable Component and Property requirements:

- BrowseName;
- DataType;
- ModellingRule derived from mandatory/optional strength;
- description with source provenance.

Methods, Objects, custom DataTypes and unresolved conditions require their complete companion
NodeSet semantics and are deliberately refused instead of approximated. Optional requirements are
authorable, but the profile checker still treats absence as compliant when a server omits them.

## 3. Verify the server, not the request

```python
model = build_companion_model("Pump profile", requirements)
reports = await AddressSpaceAuthor(client, namespace_index=2).author_model(model.types)
verification = check_companion_profile("Pump profile", requirements, reports)
if not verification.compliant:
    stop_commissioning(verification.blockers)
```

The returned `TypeReport` is read from the server. `spec_deviations` from Chapter 16 catches a
reused type whose existing DataType no longer matches the profile. A write success followed by an
empty check is not a conformance claim.

## 4. Run and verify

```console
uv run python examples/ch23_applying_companion_spec.py
```

In UaExpert or Prosys, browse `CompanionMachineType`, confirm its ModellingRules and DataTypes,
and compare each Description with the printed profile source. Delete or change one declaration and
rerun the verification: the report must fail on evidence from the server, independent of the
Python profile object.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Authoring from a list of names without DataTypes | unusable or guessed declarations | require a complete model requirement |
| Treating an AddNodes success as conformance | reused or drifted nodes go unnoticed | reread and apply the profile checker |
| Inventing support for unresolved NodeClasses | an implementation silently approximates the spec | refuse the requirement and add verified authoring later |

**Exercise:** Remove the `source` field from one requirement, rerun the conversion, then correct it.
After authoring, edit only the expected DataType and prove the read-back report fails. Success is a
local refusal for missing evidence and a server-observed mismatch for the changed contract.

## 6. What's next

Chapter 24 adds coexistence with a vendor model and explicit fallback when profiles overlap or are
only partly implemented.
