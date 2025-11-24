# Move Semantics in C++ and Unreal Engine

## Critical Principle: Moved-From Objects Are in a Valid but Unspecified State

**NEVER access a moved-from object except to:**
1. Destroy it
2. Reassign it a new value

## 1. Understanding Move Semantics

### 1.1 What Happens During a Move

```cpp
std::vector<int> Source = {1, 2, 3, 4, 5};
std::vector<int> Destination = std::move(Source);

// ❌ WRONG: Source is now in an unspecified state
int Size = Source.size();  // May be 0, may be 5, undefined!
Source[0] = 10;            // Undefined behavior!

// ✅ CORRECT: Only safe operations
Source.clear();            // Reassign to known state
Source = {6, 7, 8};        // Reassign new value
// Source is destroyed automatically at end of scope - this is safe
```

### 1.2 The Mental Model

Think of `std::move()` as **transferring ownership and invalidating the source**:
- The source object's resources (memory, handles, etc.) are transferred
- The source becomes a "zombie" - technically alive but should not be used
- The source's state is implementation-defined

## 2. Common Hallucination Patterns to Avoid

### 2.1 Use-After-Move for Logging

```cpp
// ❌ WRONG: LLM hallucination pattern
void ProcessData(std::vector<FMyData> MyVector)
{
    DataProcessor->SetData(std::move(MyVector));
    
    // HALLUCINATION: Treating MyVector as still valid
    UE_LOG(LogTemp, Log, TEXT("Processed %d items"), MyVector.Num());
}

// ✅ CORRECT: Capture size before move
void ProcessData(std::vector<FMyData> MyVector)
{
    const int32 ItemCount = MyVector.Num();
    DataProcessor->SetData(std::move(MyVector));
    
    UE_LOG(LogTemp, Log, TEXT("Processed %d items"), ItemCount);
}
```

### 2.2 Conditional Access After Move

```cpp
// ❌ WRONG: Checking moved-from object
TArray<FString> Names = GetNames();
OtherSystem->TakeOwnership(MoveTemp(Names));

if (Names.Num() > 0)  // WRONG: Names is moved-from!
{
    // This code path is undefined behavior
}

// ✅ CORRECT: Check before move
TArray<FString> Names = GetNames();
const bool bHadNames = Names.Num() > 0;

OtherSystem->TakeOwnership(MoveTemp(Names));

if (bHadNames)
{
    // Safe: using captured state
}
```

### 2.3 Iteration After Move

```cpp
// ❌ WRONG: Iterating moved-from container
TMap<FName, UObject*> ObjectMap = BuildMap();
Registry->RegisterAll(MoveTemp(ObjectMap));

// HALLUCINATION: Treating ObjectMap as still valid
for (const auto& Pair : ObjectMap)  // Undefined behavior!
{
    UE_LOG(LogTemp, Log, TEXT("Registered: %s"), *Pair.Key.ToString());
}

// ✅ CORRECT: Iterate before move
TMap<FName, UObject*> ObjectMap = BuildMap();

for (const auto& Pair : ObjectMap)
{
    UE_LOG(LogTemp, Log, TEXT("Registering: %s"), *Pair.Key.ToString());
}

Registry->RegisterAll(MoveTemp(ObjectMap));
```

## 3. Unreal Engine Specific Considerations

### 3.1 MoveTemp vs std::move

Unreal Engine provides `MoveTemp()` which is equivalent to `std::move()`:

```cpp
// Both are equivalent
TArray<int32> Dest1 = std::move(Source);
TArray<int32> Dest2 = MoveTemp(Source);  // Unreal's version
```

**Use `MoveTemp()` in Unreal Engine code for consistency.**

### 3.2 Unreal Container Move Behavior

```cpp
TArray<FMyStruct> SourceArray;
SourceArray.Add(FMyStruct());

TArray<FMyStruct> DestArray = MoveTemp(SourceArray);

// After move:
// - SourceArray.Num() is likely 0, but NOT guaranteed
// - SourceArray's internal buffer may be nullptr or may still point to old memory
// - Accessing SourceArray[0] is UNDEFINED BEHAVIOR
```

### 3.3 Smart Pointers and Move Semantics

```cpp
// ❌ WRONG: Using TUniquePtr after move
TUniquePtr<FMyClass> UniquePtr = MakeUnique<FMyClass>();
OtherSystem->TakeOwnership(MoveTemp(UniquePtr));

if (UniquePtr.IsValid())  // WRONG: UniquePtr is moved-from!
{
    UniquePtr->DoSomething();  // Undefined behavior!
}

// ✅ CORRECT: TUniquePtr guarantees nullptr after move
TUniquePtr<FMyClass> UniquePtr = MakeUnique<FMyClass>();
const bool bWasValid = UniquePtr.IsValid();

OtherSystem->TakeOwnership(MoveTemp(UniquePtr));

// UniquePtr is guaranteed to be nullptr after move
check(UniquePtr.Get() == nullptr);  // This is safe and will pass
```

**Exception:** `TUniquePtr` and `TSharedPtr` are guaranteed to be null after move, making them safer.

## 4. Safe Patterns for Move Operations

### 4.1 Capture State Before Move

```cpp
// Pattern: Extract all needed information BEFORE moving
TArray<FActorData> ActorData = GatherActorData();

// Capture what you need
const int32 ActorCount = ActorData.Num();
const bool bHasData = ActorCount > 0;
const FActorData* FirstActor = bHasData ? &ActorData[0] : nullptr;
const FString FirstActorName = FirstActor ? FirstActor->Name : TEXT("None");

// Now safe to move
ProcessingSystem->SetActorData(MoveTemp(ActorData));

// Use captured values
UE_LOG(LogTemp, Log, TEXT("Moved %d actors, first: %s"), ActorCount, *FirstActorName);
```

### 4.2 Move and Reassign Pattern

```cpp
// Pattern: Move, then immediately reassign if you need to reuse the variable
TArray<FString> Buffer = LoadData();

ProcessData(MoveTemp(Buffer));

// If you need to reuse Buffer, reassign it
Buffer = LoadMoreData();  // Safe: Buffer is reassigned
Buffer.Empty();           // Safe: Buffer is reset to known state
```

### 4.3 Scope-Based Move Pattern

```cpp
// Pattern: Use scoping to make move operations obvious
void ProcessInBatches()
{
    {
        TArray<FBatchData> Batch = PrepareBatch();
        const int32 BatchSize = Batch.Num();
        
        Processor->Submit(MoveTemp(Batch));
        // Batch goes out of scope here - clear intent
        
        UE_LOG(LogTemp, Log, TEXT("Submitted batch of %d"), BatchSize);
    }
    
    // Batch no longer exists - impossible to misuse
}
```

## 5. Detection and Prevention Strategies

### 5.1 Code Review Checklist

When reviewing code with move operations:

- [ ] Is any moved-from variable accessed after the move?
- [ ] Are there any branches where a variable might be conditionally moved?
- [ ] Is state captured before move operations for logging/validation?
- [ ] Are moved-from variables either destroyed or reassigned before reuse?

### 5.2 Static Analysis Patterns

Look for these patterns in code:

```cpp
// Pattern to detect: Variable used after std::move/MoveTemp
std::move(X);     // or MoveTemp(X)
// ... any code ...
X.anything();     // ⚠️ Potential use-after-move
```

### 5.3 Naming Convention

Consider using a naming convention to make moves explicit:

```cpp
// Option 1: Rename after move (verbose but clear)
TArray<int32> Data = GetData();
TArray<int32> DataMoved = MoveTemp(Data);
// Data is clearly moved, DataMoved is the new name

// Option 2: Use temporary scope
{
    TArray<int32> Data = GetData();
    ProcessData(MoveTemp(Data));
}
// Data no longer exists
```

## 6. Common Misconceptions

### 6.1 "Moved-from means empty"

```cpp
// ❌ WRONG ASSUMPTION
TArray<int32> Source = {1, 2, 3};
TArray<int32> Dest = MoveTemp(Source);

// WRONG: Assuming Source.Num() == 0
// REALITY: Source.Num() is unspecified, could be 0, could be 3
```

### 6.2 "I can check if it was moved"

```cpp
// ❌ NO RELIABLE WAY TO CHECK
TArray<int32> Data = {1, 2, 3};
ProcessData(MoveTemp(Data));

// WRONG: No standard way to detect if Data was moved
// Data.Num() might still return 3!
// Data might still have valid memory!
```

### 6.3 "Move is like a copy"

```cpp
// ❌ WRONG MENTAL MODEL
// Move is NOT a copy - it's a transfer of ownership
// After move, source is invalidated, not duplicated
```

## 7. When to Use Move Semantics

### 7.1 Good Use Cases

```cpp
// ✅ Returning large objects from functions
TArray<FLargeData> CreateLargeDataset()
{
    TArray<FLargeData> Result;
    // ... populate Result ...
    return Result;  // Implicitly moved (RVO/NRVO)
}

// ✅ Transferring ownership to containers
TArray<TUniquePtr<FMyClass>> Container;
Container.Add(MoveTemp(UniquePtr));  // Transfer ownership

// ✅ Swapping without copies
TArray<int32> A, B;
Swap(A, B);  // Implemented with moves, not copies
```

### 7.2 When NOT to Use Move

```cpp
// ❌ Don't move small, cheap-to-copy types
int32 Value = 42;
int32 Other = std::move(Value);  // Pointless, int is cheap to copy

// ❌ Don't move when you need the original
TArray<int32> Data = GetData();
ProcessData(MoveTemp(Data));
ValidateData(Data);  // WRONG: Data is moved!

// ✅ Use const reference instead
void ProcessData(const TArray<int32>& Data);
```

## 8. Summary: The Golden Rules

1. **After `std::move()` or `MoveTemp()`, treat the source as dead**
2. **Only destroy or reassign moved-from objects**
3. **Capture any needed state BEFORE moving**
4. **Never access members, call methods, or check state of moved-from objects**
5. **Use smart pointers when you need guaranteed post-move state**
6. **When in doubt, don't move - use const references**

## 9. Quick Reference

```cpp
// ❌ NEVER DO THIS
auto x = std::move(y);
y.DoSomething();        // WRONG
if (y.IsValid())        // WRONG
int size = y.Num();     // WRONG
for (auto& item : y)    // WRONG

// ✅ ALWAYS DO THIS
int size = y.Num();     // Capture first
auto x = std::move(y);  // Then move
// Never touch y again (except to destroy or reassign)
```

---

**Remember:** Move semantics are about *transfer of ownership*, not *copying with side effects*. Once moved, the source is a ghost - don't try to communicate with it.
