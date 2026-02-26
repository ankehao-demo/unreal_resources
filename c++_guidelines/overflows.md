# Buffer Overflow and Integer Overflow Prevention Guide

## Purpose
This document serves as a critical reference to prevent common security vulnerabilities in C++ code generation, particularly buffer overflows and integer overflows that are frequently introduced by LLMs trained on legacy codebases.

---

## 1. Buffer Overflow Prevention

### 1.1 String Handling - ALWAYS Use Modern C++

❌ **NEVER USE:**
```cpp
char buffer[256];
strcpy(buffer, input);  // UNSAFE - no bounds checking
strcat(buffer, suffix); // UNSAFE - no bounds checking
sprintf(buffer, "%s", input); // UNSAFE - no bounds checking
gets(buffer); // UNSAFE - deprecated, no bounds checking
```

✅ **ALWAYS USE:**
```cpp
FString SafeString = Input;  // Unreal Engine string
std::string SafeString = Input;  // Standard C++ string

// For fixed-size buffers when absolutely necessary:
char buffer[256];
strncpy(buffer, input, sizeof(buffer) - 1);
buffer[sizeof(buffer) - 1] = '\0';  // Ensure null termination

// Better: use snprintf
snprintf(buffer, sizeof(buffer), "%s", input);
```

### 1.2 Array Access - Bounds Checking

❌ **NEVER USE:**
```cpp
int arr[10];
arr[index] = value;  // No bounds checking - potential overflow

TArray<int32> MyArray;
MyArray[Index] = Value;  // Crashes if out of bounds, but no validation
```

✅ **ALWAYS USE:**
```cpp
// Validate before access
if (Index >= 0 && Index < MyArray.Num())
{
    MyArray[Index] = Value;
}

// Or use safe accessors
if (MyArray.IsValidIndex(Index))
{
    MyArray[Index] = Value;
}

// For std::vector
if (Index >= 0 && Index < static_cast<int32>(MyVector.size()))
{
    MyVector[Index] = Value;
}
```

### 1.3 Memory Allocation

❌ **NEVER USE:**
```cpp
char* buffer = new char[size];
memcpy(buffer, source, sourceSize);  // No validation that sourceSize <= size
```

✅ **ALWAYS USE:**
```cpp
TArray<uint8> Buffer;
Buffer.SetNum(Size);

// Validate before copy
if (SourceSize <= Buffer.Num())
{
    FMemory::Memcpy(Buffer.GetData(), Source, SourceSize);
}

// Or use std::vector with bounds checking
std::vector<uint8_t> Buffer(Size);
if (SourceSize <= Buffer.size())
{
    std::memcpy(Buffer.data(), Source, SourceSize);
}
```

---

## 2. Integer Overflow Prevention

### 2.1 Arithmetic Operations - Game Logic

❌ **DANGEROUS PATTERNS:**
```cpp
// Health/Damage calculations
int32 NewHealth = CurrentHealth + HealAmount;  // Can overflow

// Currency/Score
int32 NewGold = CurrentGold + EarnedGold;  // Can overflow

// Experience points
uint32 NewXP = CurrentXP + GainedXP;  // Can wrap around

// Multiplication without checks
int32 TotalDamage = BaseDamage * Multiplier;  // Can overflow
```

✅ **SAFE PATTERNS:**
```cpp
// Health with clamping
int32 NewHealth = FMath::Clamp(CurrentHealth + HealAmount, 0, MaxHealth);

// Currency with overflow check
int64 TempGold = static_cast<int64>(CurrentGold) + static_cast<int64>(EarnedGold);
int32 NewGold = FMath::Clamp(TempGold, 0LL, static_cast<int64>(MAX_int32));

// Or use checked arithmetic
if (CurrentGold <= MAX_int32 - EarnedGold)
{
    CurrentGold += EarnedGold;
}
else
{
    CurrentGold = MAX_int32;  // Cap at maximum
    UE_LOG(LogGame, Warning, TEXT("Gold overflow prevented"));
}

// Multiplication with pre-check
if (Multiplier == 0 || BaseDamage <= MAX_int32 / Multiplier)
{
    TotalDamage = BaseDamage * Multiplier;
}
else
{
    TotalDamage = MAX_int32;  // Cap at maximum
}
```

### 2.2 Size Calculations

❌ **DANGEROUS:**
```cpp
int32 BufferSize = Width * Height * BytesPerPixel;  // Can overflow
TArray<uint8> Buffer;
Buffer.SetNum(BufferSize);  // May allocate wrong size or crash
```

✅ **SAFE:**
```cpp
// Use 64-bit for intermediate calculations
int64 BufferSize64 = static_cast<int64>(Width) * static_cast<int64>(Height) * static_cast<int64>(BytesPerPixel);

if (BufferSize64 > MAX_int32)
{
    UE_LOG(LogTemp, Error, TEXT("Buffer size too large: %lld"), BufferSize64);
    return false;
}

int32 BufferSize = static_cast<int32>(BufferSize64);
TArray<uint8> Buffer;
Buffer.SetNum(BufferSize);
```

### 2.3 Loop Counters and Indices

❌ **DANGEROUS:**
```cpp
// Unsigned underflow
for (uint32 i = Array.Num() - 1; i >= 0; --i)  // INFINITE LOOP when i wraps
{
    ProcessElement(Array[i]);
}

// Signed overflow in increment
for (int32 i = StartValue; i < EndValue; i += Step)  // Can overflow if Step is large
{
    Process(i);
}
```

✅ **SAFE:**
```cpp
// Use signed integers for reverse iteration
for (int32 i = Array.Num() - 1; i >= 0; --i)
{
    ProcessElement(Array[i]);
}

// Or use range-based for loop
for (const auto& Element : Array)
{
    ProcessElement(Element);
}

// Check for overflow in stepped loops
int32 i = StartValue;
while (i < EndValue)
{
    Process(i);
    
    // Check before incrementing
    if (i > MAX_int32 - Step)
    {
        break;  // Would overflow
    }
    i += Step;
}
```

---

## 3. Unreal Engine Specific Patterns

### 3.1 Safe Container Usage

```cpp
// Always validate indices
if (MyArray.IsValidIndex(Index))
{
    return MyArray[Index];
}

// Use range-checked access
const FMyStruct* Element = MyArray.FindByKey(Key);
if (Element)
{
    // Safe to use Element
}

// Iterate safely
for (int32 i = 0; i < MyArray.Num(); ++i)
{
    ProcessElement(MyArray[i]);
}
```

### 3.2 Network Replication Safety

```cpp
// Validate replicated values
UFUNCTION()
void OnRep_Health()
{
    // Clamp replicated values to prevent exploits
    Health = FMath::Clamp(Health, 0.0f, MaxHealth);
}

UFUNCTION(Server, Reliable, WithValidation)
void ServerSetCurrency(int32 NewAmount);

bool ServerSetCurrency_Validate(int32 NewAmount)
{
    // Validate on server to prevent client exploits
    return NewAmount >= 0 && NewAmount <= MaxCurrency;
}
```

---

## 4. Code Review Checklist

When generating or reviewing C++ code, ALWAYS check:

- [ ] No use of `strcpy`, `strcat`, `sprintf`, `gets`
- [ ] All array accesses are bounds-checked
- [ ] Integer arithmetic in game logic uses clamping or overflow checks
- [ ] Size calculations use 64-bit intermediate values
- [ ] Loop counters cannot overflow or underflow
- [ ] Network-replicated values are validated
- [ ] User input is sanitized and validated
- [ ] Memory allocations check for size validity
- [ ] Prefer `FString`/`std::string` over C-style char arrays
- [ ] Use `TArray` with `IsValidIndex()` checks

---

## 5. Quick Reference: Safe Alternatives

| Unsafe | Safe Alternative |
|--------|------------------|
| `strcpy(dest, src)` | `FString`, `std::string`, or `strncpy` with null termination |
| `arr[i]` | `if (arr.IsValidIndex(i)) arr[i]` |
| `a + b` (integers) | `FMath::Clamp()` or overflow check |
| `a * b` (integers) | Pre-check: `if (a <= MAX/b)` |
| `char buf[N]` | `FString`, `TArray<uint8>`, `std::string` |
| `new char[size]` | `TArray<uint8>`, `std::vector<uint8_t>` |
| Unsigned loop down | Signed integer or range-based for |

---

## 6. Testing for Vulnerabilities

```cpp
// Always test boundary conditions
void TestOverflowProtection()
{
    // Test maximum values
    int32 MaxHealth = MAX_int32;
    int32 HealAmount = 1000;
    int32 Result = FMath::Clamp(MaxHealth + HealAmount, 0, MaxHealth);
    check(Result == MaxHealth);  // Should not overflow
    
    // Test negative values
    int32 NegativeHealth = -100;
    Result = FMath::Clamp(NegativeHealth, 0, MaxHealth);
    check(Result == 0);  // Should clamp to 0
    
    // Test array bounds
    TArray<int32> TestArray;
    TestArray.Add(1);
    check(!TestArray.IsValidIndex(-1));
    check(!TestArray.IsValidIndex(1));
    check(TestArray.IsValidIndex(0));
}
```

---

## 7. Unreal Engine FMath Safety Functions

```cpp
// Clamping
int32 Safe = FMath::Clamp(Value, MinValue, MaxValue);

// Absolute value (safe for signed types)
int32 AbsVal = FMath::Abs(Value);
// WARNING: FMath::Abs(MIN_int32) is undefined behavior
// Check: if (Value == MIN_int32) { /* handle specially */ }

// Safe division
float Result = (Divisor != 0.0f) ? Dividend / Divisor : 0.0f;

// Power of 2 alignment (common in rendering/memory)
uint32 Aligned = Align(Size, Alignment);  // Alignment must be power of 2

// TNumericLimits for type-safe bounds
int32 MaxVal = TNumericLimits<int32>::Max();  // Preferred over MAX_int32 in templates
int32 MinVal = TNumericLimits<int32>::Min();
```

---

## Remember

**When in doubt, prefer safety over performance.** Modern compilers optimize safe code effectively, and the cost of a bounds check is negligible compared to the security risk of an overflow vulnerability.

## Cross-References

- For iterator safety: See `iterator_invalidation.md`
- For move semantics safety: See `move_semantics.md`
- For smart pointer safety: See `unreal_smart_pointers.md`
