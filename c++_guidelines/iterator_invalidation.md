# Iterator Invalidation in C++

## Critical Rule
**NEVER modify a container while iterating over it unless you understand the exact invalidation rules for that container type.**

## The Core Problem

LLMs trained on Python/JavaScript often hallucinate unsafe C++ patterns because:
- In Python: `for item in list: list.append(x)` works (iterates over original elements)
- In C++: Similar patterns cause **undefined behavior** due to iterator invalidation

## Common Failure Patterns

### ❌ WRONG: Modifying vector during iteration
```cpp
// DANGEROUS - Iterator invalidation!
std::vector<int> numbers = {1, 2, 3};
for (auto it = numbers.begin(); it != numbers.end(); ++it) {
    if (*it > 0) {
        numbers.push_back(*it * 2);  // ⚠️ Invalidates 'it'!
    }
}
```

**Why this fails:**
1. `push_back()` may trigger reallocation
2. Reallocation moves all elements to new memory
3. Iterator `it` now points to deallocated memory
4. **Result: Segfault or undefined behavior**

### ❌ WRONG: Erasing during range-based for
```cpp
// DANGEROUS - Iterator invalidation!
std::vector<int> numbers = {1, 2, 3, 4, 5};
for (int num : numbers) {
    if (num % 2 == 0) {
        numbers.erase(std::remove(numbers.begin(), numbers.end(), num));  // ⚠️ Invalidates internal iterator!
    }
}
```

### ❌ WRONG: Modifying map during iteration
```cpp
// DANGEROUS - Iterator invalidation!
std::map<int, std::string> data = {{1, "a"}, {2, "b"}};
for (auto& [key, value] : data) {
    if (key > 0) {
        data[key + 10] = value;  // ⚠️ May invalidate iterator!
    }
}
```

## Container-Specific Invalidation Rules

### std::vector / std::string
| Operation | Invalidates |
|-----------|-------------|
| `push_back()` / `emplace_back()` | **All** iterators if reallocation occurs |
| `insert()` | **All** iterators at/after insertion point |
| `erase()` | Iterators at/after erased element |
| `clear()` | **All** iterators |
| `resize()` | **All** iterators if capacity changes |

### std::deque
| Operation | Invalidates |
|-----------|-------------|
| `push_back()` / `push_front()` | All iterators (but not references) |
| `insert()` | **All** iterators and references |
| `erase()` | **All** iterators and references |

### std::list / std::forward_list
| Operation | Invalidates |
|-----------|-------------|
| `push_back()` / `push_front()` | **None** ✅ |
| `insert()` | **None** ✅ |
| `erase()` | **Only** the erased element's iterator |

### std::map / std::set / std::unordered_map / std::unordered_set
| Operation | Invalidates |
|-----------|-------------|
| `insert()` / `emplace()` | **None** ✅ (except unordered on rehash) |
| `erase()` | **Only** the erased element's iterator |
| `clear()` | **All** iterators |

## Safe Patterns

### ✅ Pattern 1: Collect indices/keys first
```cpp
// Safe: Two-pass approach
std::vector<int> numbers = {1, 2, 3};
std::vector<int> to_add;

for (int num : numbers) {
    if (num > 0) {
        to_add.push_back(num * 2);
    }
}

numbers.insert(numbers.end(), to_add.begin(), to_add.end());
```

### ✅ Pattern 2: Iterate backwards for deletion
```cpp
// Safe: Iterate backwards when erasing
std::vector<int> numbers = {1, 2, 3, 4, 5};
for (int i = numbers.size() - 1; i >= 0; --i) {
    if (numbers[i] % 2 == 0) {
        numbers.erase(numbers.begin() + i);
    }
}
```

### ✅ Pattern 3: Use erase-remove idiom
```cpp
// Safe: Single-pass removal
std::vector<int> numbers = {1, 2, 3, 4, 5};
numbers.erase(
    std::remove_if(numbers.begin(), numbers.end(), 
                   [](int n) { return n % 2 == 0; }),
    numbers.end()
);
```

### ✅ Pattern 4: Use returned iterator from erase
```cpp
// Safe: Update iterator after erase
std::vector<int> numbers = {1, 2, 3, 4, 5};
for (auto it = numbers.begin(); it != numbers.end(); ) {
    if (*it % 2 == 0) {
        it = numbers.erase(it);  // erase() returns next valid iterator
    } else {
        ++it;
    }
}
```

### ✅ Pattern 5: Reserve capacity upfront
```cpp
// Safe: Pre-allocate to avoid reallocation
std::vector<int> numbers = {1, 2, 3};
numbers.reserve(numbers.size() * 2);  // Ensure no reallocation

// Now safe to iterate and add (but still prefer two-pass)
size_t original_size = numbers.size();
for (size_t i = 0; i < original_size; ++i) {
    if (numbers[i] > 0) {
        numbers.push_back(numbers[i] * 2);
    }
}
```

### ✅ Pattern 6: Use list for frequent insertions during iteration
```cpp
// Safe: std::list doesn't invalidate on insert
std::list<int> numbers = {1, 2, 3};
for (auto it = numbers.begin(); it != numbers.end(); ++it) {
    if (*it > 0) {
        numbers.push_back(*it * 2);  // Safe with list
    }
}
```

## Unreal Engine Specific Considerations

### TArray (Unreal's vector equivalent)
```cpp
// ❌ WRONG
TArray<int32> Numbers = {1, 2, 3};
for (int32 Num : Numbers) {
    if (Num > 0) {
        Numbers.Add(Num * 2);  // ⚠️ Invalidates iterator!
    }
}

// ✅ CORRECT
TArray<int32> Numbers = {1, 2, 3};
TArray<int32> ToAdd;
for (int32 Num : Numbers) {
    if (Num > 0) {
        ToAdd.Add(Num * 2);
    }
}
Numbers.Append(ToAdd);
```

### TMap / TSet
```cpp
// ❌ WRONG
TMap<int32, FString> Data;
for (auto& Pair : Data) {
    if (Pair.Key > 0) {
        Data.Add(Pair.Key + 10, Pair.Value);  // ⚠️ May invalidate!
    }
}

// ✅ CORRECT
TMap<int32, FString> Data;
TMap<int32, FString> ToAdd;
for (const auto& Pair : Data) {
    if (Pair.Key > 0) {
        ToAdd.Add(Pair.Key + 10, Pair.Value);
    }
}
Data.Append(ToAdd);
```

## Detection Checklist

Before generating code that iterates over a container, verify:

1. ✅ **Am I modifying the container inside the loop?**
   - Adding elements? → Use two-pass or reserve
   - Removing elements? → Use erase-remove or iterate backwards
   - Modifying structure? → Collect changes first

2. ✅ **What container type am I using?**
   - `vector`/`TArray`? → High invalidation risk
   - `map`/`TMap`? → Moderate risk (insertions may rehash)
   - `list`? → Lower risk (but erase still invalidates)

3. ✅ **Can I use a standard algorithm instead?**
   - `std::remove_if` + `erase()`
   - `std::copy_if` to new container
   - `std::transform` with output iterator

4. ✅ **Is this pattern safe in Python/JS but unsafe in C++?**
   - If yes, redesign with two-pass approach

## Mental Model

Think of C++ iterators as **raw pointers into memory**:
- When container reallocates → memory moves → iterator = dangling pointer
- When container restructures → internal layout changes → iterator = invalid

**Always assume modification invalidates iterators unless you've verified the specific container's guarantees.**

## Quick Reference

```cpp
// ❌ NEVER DO THIS
for (auto it = container.begin(); it != container.end(); ++it) {
    container.push_back(x);      // Modification during iteration
    container.insert(it, x);     // Modification during iteration
    container.erase(it);         // Without updating iterator
}

// ✅ ALWAYS DO THIS
// Option 1: Two-pass
std::vector<T> changes;
for (const auto& item : container) {
    // collect changes
}
// apply changes

// Option 2: Proper iterator handling
for (auto it = container.begin(); it != container.end(); ) {
    if (should_erase) {
        it = container.erase(it);  // Update iterator
    } else {
        ++it;
    }
}
```

## Summary

**Default to two-pass approaches** when modifying containers during iteration. Only use single-pass techniques when you've verified:
1. The specific container's invalidation rules
2. The operation doesn't invalidate your iterator
3. You're correctly updating iterators after modifications

When in doubt, **separate reading from writing**.

## Unreal Engine Iterator Utilities

### TArray::RemoveAll (Preferred for UE)
```cpp
// UE-idiomatic removal: returns number of elements removed
int32 Removed = MyArray.RemoveAll([](const FMyStruct& Item)
{
    return Item.bShouldRemove;
});
```

### TArray::FilterByPredicate
```cpp
// Create filtered copy without modifying original
TArray<FMyStruct> Filtered = MyArray.FilterByPredicate([](const FMyStruct& Item)
{
    return Item.bIsValid;
});
```

### TMap Safe Iteration with RemoveCurrent
```cpp
// Safe removal during TMap iteration
for (auto It = MyMap.CreateIterator(); It; ++It)
{
    if (It->Value.bExpired)
    {
        It.RemoveCurrent();  // Safe: iterator handles invalidation
    }
}
```

## Cross-References

- For move semantics safety: See `move_semantics.md`
- For overflow prevention: See `overflows.md`
