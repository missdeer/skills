# Review checklist by chapter

Based on the [bundled C++ Core Guidelines](CppCoreGuidelines.md), dated Jun 14, 2026, from [upstream commit `5baf9fe252d034e8363217efc6e12c2215f2a442`](https://github.com/isocpp/CppCoreGuidelines/blob/5baf9fe252d034e8363217efc6e12c2215f2a442/CppCoreGuidelines.md). The [upstream license](CppCoreGuidelines.LICENSE) accompanies the copy. Each prompt uses the project rule when one applies and the upstream guideline for points the project leaves open. Confirm exceptions, language-version assumptions, and framework constraints when a finding depends on them.

## P — Philosophy

- Look for code that hides intent, relies on nonstandard behavior outside a platform boundary, or encodes a domain guarantee in a comment when a type or compile-time check could enforce it. Check that runtime validation happens before unsafe work. (P.1–P.7)
- Trace leaked resources and avoidable work. Prefer immutable state and existing facilities that contain low-level operations. Use suitable tools to corroborate assertions. (P.8–P.13)

## I — Interfaces

- Identify implicit inputs, mutable globals, singletons, and cross-file static initialization dependencies. Check domain types, units, same-typed argument order, and preconditions and postconditions at actual call sites. (I.1–I.8, I.22–I.24)
- Check template constraints, failure signaling, ownership transfer, nullable versus required objects, and the extent of buffers. (I.9–I.13)
- Where a hierarchy or library boundary is involved, check the separation of interface and implementation, cross-compiler ABI and binary compatibility. Isolate unavoidable low-level or legacy interfaces. (I.25–I.27, I.30)

## F — Functions

- Check naming, cohesion, length, nesting, side effects, unused arguments, and whether a named operation or local lambda makes the contract easier to follow. Check `constexpr`, `inline`, and `noexcept` against actual call requirements. (F.1–F.11, F.56)
- Match passing mode to intent. Look for expensive copies, unintended mutation, incorrect consumption or forwarding, output parameters, and ambiguous multiple results. Verify nullability, bounds, zero termination, and ownership in pointer-like parameters. (F.15–F.27, F.60)
- Check returned pointers, references, and views for dangling objects or temporaries. Check assignment return types, unnecessary moves on local returns, and cv-qualification on returned values. Inspect escaping, stored, queued and cross-thread lambdas for reference captures, implicit `this` and destruction order. (F.42–F.55)

## C — Classes and class hierarchies

- Identify invariants and their enforcement. Check representation exposure, whether a value type suffices, declaration and initialization order, implicit conversions, default initialization, and complete construction on every successful path. (C.1–C.13, C.40–C.52)
- Check Rule of Zero/Five implications, copy/move consistency and self-assignment, moved-from validity, destruction of owned resources, and non-throwing cleanup. Check defaulted and deleted operations, construction-time virtual dispatch, `swap`, equality, hashing, and bytewise copying. (C.20–C.37, C.60–C.90)
- For containers and handles, check empty/default state, value versus resource semantics, move and initialization contracts, and pointer-like operators. Review lambda state per F. (C.con, C.lambdas)
- For polymorphism, check interface versus implementation inheritance, base deletion and destructor access, override declarations, slicing, clone behavior, hidden overloads, default arguments, downcast failure, and base/derived arrays. Check whether added inheritance or virtual calls are justified by the design. (C.hier, C.hierclass, C.hier-access)
- Check overloaded operators for conventional meaning, symmetry, lookup and implicit conversions. Check unions for an enforced active-member tag, correct construction and destruction, and type punning. (C.over, C.union)

## Enum — Enumerations

- Use an enum to express a closed set of related values. Check scope, implicit conversion, operations, and whether a fixed representation or numeric value is needed for flags, serialization, protocol, or ABI. Apply project naming conventions and inspect handling of unknown external values. (Enum.1–Enum.8)

## R — Resource management

- For memory, files, locks, and platform handles, identify the owner and trace acquisition, transfer and release through failure, early return and destruction. Check allocation/deallocation pairing, delayed handoff to an owner, and needless allocation. (R.1–R.6, R.10–R.15)
- Separate borrows, exclusive owners, shared owners and observers. Check unnecessary shared ownership, cycles, reseating and lifetimes of pointers borrowed from smart pointers. For QObject APIs, verify parent or other documented ownership and the point where it transfers. (R.20–R.37)

## ES — Expressions and statements

- Check scope, shadowing, initialization before use, duplicated intent, unintended `auto` deduction and brace-initialization overloads. Distinguish macros required by a framework from macros that obscure types or evaluation. (ES.1–ES.34)
- Check order of evaluation, side effects, narrowing, unsafe casting, pointer bounds and validity, slicing, allocation pairing, and moves or uses after move. (ES.40–ES.65)
- Trace loop termination and indices, switch fallthrough and defaults, early exits, and empty or temporary statements. Check arithmetic across supported value ranges for signed/unsigned mixing, overflow, underflow, invalid divisors, and index conversions. (ES.70–ES.87, ES.100–ES.107)

## Per — Performance

- Identify the workload and hot path before treating a change as a performance concern. Check complexity, repeated work, excessive allocations or indirection, and memory locality. Ground comparative claims in measurements or demonstrate the added work on a concrete path. (Per.1–Per.7, Per.10–Per.19)
- For latency-sensitive paths, check allocations and avoidable context switches at the actual point of use. (Per.15, Per.30)

## CP — Concurrency and parallelism

- Determine where code runs, what state is shared, what orders conflicting accesses, and how tasks stop or join. Check lock lifetime, lock order, callbacks under lock, predicate waits, and unnamed lock guards. Inspect values and pointers crossing thread or task boundaries. (CP.1–CP.50)
- Trace coroutine captures and reference parameters through suspension. Verify locks are released before suspension and that pending operations can complete after cancellation or object destruction. (CP.coro)
- For parallel work, message passing and vectorization, inspect independent work, cross-task lifetimes and result transfer. For lock-free code, verify atomic ordering, publication, reclamation, and the need for the design on supported targets. Check one-time initialization and any uses of `volatile`. (CP.par, CP.mess, CP.vec, CP.free, CP.etc)

## E — Error handling

- Trace failures through rollback, cleanup and propagation. Check invariants, partially updated state, and loss of diagnostic context. Follow the applicable exception, result, or error-code contract and verify callers handle it. (E.1–E.8, E.25–E.28)
- Check `noexcept` against transitive calls. Verify cleanup, deallocation and `swap` cannot fail. Check exception types, catch-by-reference, catch order and where recovery belongs if exceptions are used. (E.12–E.19, E.30–E.31)

## Con — Constants and immutability

- Check which objects and buffers are intended to change and where mutation is permitted. Verify member function constness, read-only arguments, logical constness, and values suitable for compile-time evaluation. (Con.1–Con.5)

## T — Templates and generic programming

- Check what the abstraction generalizes, which operations and semantic guarantees it requires, and whether constraints admit all intended types. Inspect overload resolution, concept refinement, default or deduced arguments, and accidental type erasure. (T.gp, T.concepts, T.con-use, T.concepts.def, T.40–T.49)
- Inspect dependent lookup and ADL, specializations and tag dispatch, initialization syntax, and unnecessary template dependencies. Verify generic assumptions against representative instantiations. (T.def, T.143–T.150)
- Check template/hierarchy boundaries and ABI, heterogeneous versus homogeneous variadic arguments, and avoid needless metaprogramming or instantiations for work that fits ordinary `constexpr` or a non-template implementation. (T.temp-hier, T.var, T.meta)

## CPL — C-style programming

- Locate C or platform ABI boundaries. Verify memory ownership and allocator pairing, nullability, length and terminator units, error codes and exception containment. Check that calling code confines C-specific handling to the boundary and uses the repository's C++ abstractions internally. (CPL.1–CPL.3)

## SF — Source files

- Check header self-sufficiency, include guards or the project equivalent, direct includes, include order and the implementation's own interface header. Inspect cycles, portable include names, accidental multiple definitions, namespaces, linkage and header-level `using namespace`. (SF.1–SF.13, SF.20–SF.22)

## SL — The Standard Library

- Check container choice, range validity, invalidation, iterator and comparator contracts, and access to the correct `std` extension points. Verify bytewise operations are valid for the affected type. (SL.1–SL.4, SL.con)
- Check string/view ownership, encoding, length, mutability and C-string termination at API boundaries. Inspect input and stream failures, flushing, and stream synchronization where relevant. (SL.str, SL.io)
- For regular expressions or time calculations, inspect input and time semantics as part of the relevant API contract. SL.regex and SL.chrono have no numbered checks in the source. Check C-library calls and avoid jumping across C++ object lifetimes with `setjmp`/`longjmp`. (SL.C)

## A — Architectural ideas

- When the change adds or changes a dependency or an interface boundary, verify the direction of dependencies, separation of stable interfaces from volatile implementation, absence of cycles, and whether an existing library already represents the reusable part. (A.1, A.2, A.4)

## NR — Non-Rules and myths

- Use this chapter to reject mechanical findings about declaration placement, number of returns, file count, or a blanket ban on exceptions. Assess two-phase initialization, cleanup via `goto`, and protected data through the concrete risks to invariants and resource ownership. (NR.1–NR.7)

## Pro — Profiles

- **Type safety.** Check uninitialized objects, casts and type punning, unchecked downcasts, raw unions, and C varargs. Cross-check the originating C, ES, and F rules.
- **Bounds safety.** Trace how extents are obtained and retained. Inspect pointer arithmetic, array decay, indexing, and iterator ranges. Check range validation before first use.
- **Lifetime safety.** Trace owners, borrows, views, iterators and captures across destruction, mutation, relocation, and asynchronous use. A source review covers applicable risks. Profile conformance requires suitable enforcement evidence.

## GSL — Guidelines support library

- Use view, ownership, contract and utility concepts to check whether the code expresses extent, nullability, ownership and invariants. Use equivalents supported by the target, such as `std::span`, an owning Qt type, a Qt view, or the project's existing contract mechanism. (GSL.view, GSL.owner, GSL.assert, GSL.util, GSL.concept, GSL.ptr)

## NL — Naming and layout suggestions

- Check misleading names and literals, comments that obscure intent, and inconsistent declaration layout. Apply the project's naming and formatter rules to identifier case, indentation, pointer/const layout and file suffixes. (NL.1–NL.27)

## Supporting material

- **Abstract, In, RF, FAQ, Glossary and Bibliography.** Use these for interpretation, terminology and provenance.
- **Appendices A–D.** Use the discussion for ambiguous rules, modernize incrementally around the changed behavior, and treat compiler and analyzer reports as evidence to confirm in context. Check a library recommendation against the project's supported dependencies.
- **To-do and unfinished text.** Treat proto-rules, removed entries, and unresolved placeholders as background. Use the established rule or actual code contract for a finding.
