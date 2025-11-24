# Header vs Source Synchronization Guide for Unreal C++

## Critical Rule: Always Update Both Files

**NEVER modify a function signature, parameter list, or declaration in one file without immediately updating the corresponding file.**

### Synchronization Checklist

When modifying any function:
1. ✅ Update the declaration in `.h` file
2. ✅ Update the implementation in `.cpp` file
3. ✅ Verify parameter types match exactly
4. ✅ Verify const-correctness matches
5. ✅ Verify return types match

### Common Synchronization Failures

#### ❌ BAD: Only updating .cpp
```cpp
// MyActor.h
void Heal(float Amount);

// MyActor.cpp - WRONG! Header not updated
void AMyActor::Heal(float Amount, bool bOverTime)
{
    // Implementation
}
```

#### ✅ GOOD: Both files synchronized
```cpp
// MyActor.h
void Heal(float Amount, bool bOverTime);

// MyActor.cpp
void AMyActor::Heal(float Amount, bool bOverTime)
{
    // Implementation
}
```

---

## Include Management: The IWYU Paradigm

### Core Principle: Include What You Use (IWYU)

**Each file must directly include every header it uses.** Do not rely on transitive includes.

### Header File (.h) Include Rules

1. **Forward Declarations First** (when possible)
   ```cpp
   // MyActor.h
   class UStaticMeshComponent;  // Forward declare
   class APlayerController;      // Forward declare
   ```

2. **Include Only What's Needed for Declaration**
   - Include headers for base classes
   - Include headers for member variable types (if not forward-declarable)
   - Include headers for inline function implementations

3. **Prefer Forward Declarations**
   - Use forward declarations for pointers and references
   - Only include full headers when necessary (inheritance, templates, inline code)

### Source File (.cpp) Include Rules

1. **Own Header First**
   ```cpp
   // MyActor.cpp
   #include "MyActor.h"  // ALWAYS first
   ```

2. **Include All Used Types**
   - Include headers for every class/function you call
   - Include headers for every type you dereference
   - Don't rely on transitive includes from your own header

---

## Common UE5 Include Patterns

### Component Includes
```cpp
// Specific component headers (UE5 style)
#include "Components/StaticMeshComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SceneComponent.h"
#include "Components/PrimitiveComponent.h"
```

### Engine Core Includes
```cpp
#include "Engine/World.h"
#include "Engine/Engine.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
```

### Utility Includes
```cpp
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetMathLibrary.h"
#include "Kismet/KismetSystemLibrary.h"
#include "TimerManager.h"
#include "DrawDebugHelpers.h"
```

---

## Hallucination Prevention

### ⚠️ Verification Required: Don't Guess Include Paths

**CRITICAL: When uncertain about an include path, verify it instead of guessing.**

### Common Patterns to Verify

```cpp
// LIKELY WRONG - Verify before using
#include "Engine.h"              // Monolithic, check if specific header exists
#include "EngineMinimal.h"       // Legacy UE4, verify if still valid
#include "Actor.h"               // Missing path prefix, likely wrong
#include "Character.h"           // Missing path prefix, likely wrong
#include "Components/Component.h" // Base class, verify actual path

// LIKELY CORRECT - But still verify
#include "GameFramework/Actor.h"
#include "GameFramework/Character.h"
#include "Components/StaticMeshComponent.h"
```

### Verification Strategies

1. **Check the project's existing includes**
   - Search codebase for how other files include the same type
   - Use grep/search: `grep -r "class UStaticMeshComponent" --include="*.h"`

2. **Look for the header file directly**
   - Search for the file: `find . -name "StaticMeshComponent.h"`
   - Check Engine/Source directory structure

3. **Compile and read the error**
   - Let the compiler tell you if the include is wrong
   - Error messages often suggest the correct path

4. **When in doubt, ask the user**
   - "I need to include `UCapsuleComponent`. Should I verify the include path in your project, or do you know it?"

### Include Path Patterns (Verify in Your Project)

| Type | Common Pattern | Verification Method |
|------|----------------|---------------------|
| `UStaticMeshComponent` | `Components/StaticMeshComponent.h` | Search for existing usage |
| `ACharacter` | `GameFramework/Character.h` | Search for existing usage |
| `UGameplayStatics` | `Kismet/GameplayStatics.h` | Search for existing usage |
| Custom classes | `ProjectName/Path/ClassName.h` | Check project structure |

---

## Verification Protocol

### Before Claiming "Done"

1. **Check Both Files**
   - Open both `.h` and `.cpp` files
   - Verify signatures match character-for-character
   - Check parameter names, types, and order

2. **Verify Includes**
   - Every type used must have its header included
   - No hallucinated includes
   - Prefer specific headers over monolithic ones

3. **Check for Linker Errors**
   - "Undefined reference" → Missing include in `.cpp`
   - "Incomplete type" → Need full include instead of forward declaration
   - "Redefinition" → Duplicate includes or missing include guards

---

## Workflow for Function Modifications

### Step-by-Step Process

1. **Read both `.h` and `.cpp` files**
   ```
   Always use read_file on both files before making changes
   ```

2. **Plan the change**
   - Identify what needs to change in `.h`
   - Identify what needs to change in `.cpp`
   - Identify any new includes needed

3. **Make synchronized edits**
   - Use multi_edit or sequential edits
   - Update `.h` declaration
   - Update `.cpp` implementation
   - Add any required includes

4. **Verify**
   - Re-read both files to confirm synchronization
   - Check that all used types are included

---

## Include Resolution Strategy

### When You See "Undefined Type" Errors

1. **Identify the type** (e.g., `UCapsuleComponent`)
2. **Determine the module** (usually matches the prefix: `U` = Unreal, `A` = Actor, `F` = Struct)
3. **Use the pattern**: `Components/[ComponentName].h` or `GameFramework/[ClassName].h`
4. **Verify in documentation** if uncertain

### Module-Specific Include Patterns

| Type Prefix | Likely Path Pattern | Example |
|-------------|---------------------|---------|
| `UCapsuleComponent` | `Components/CapsuleComponent.h` | Collision component |
| `UStaticMeshComponent` | `Components/StaticMeshComponent.h` | Mesh component |
| `ACharacter` | `GameFramework/Character.h` | Character class |
| `APlayerController` | `GameFramework/PlayerController.h` | Controller class |
| `UGameplayStatics` | `Kismet/GameplayStatics.h` | Blueprint library |
| `FTimerManager` | `TimerManager.h` | Timer utilities |

---

## Red Flags: Stop and Verify

### 🚨 Immediate Verification Required

- Modifying function parameters → Check both `.h` and `.cpp`
- Adding a new function → Declare in `.h`, implement in `.cpp`
- Changing return type → Update both files
- Using a new class → Include its header in `.cpp`
- Compiler error about undefined type → Check includes, not forward declarations
- Linker error about undefined reference → Missing include in `.cpp`

---

## Template for Self-Verification

Before responding to user with "done":

```
□ Did I read both .h and .cpp files?
□ Did I update both files if signatures changed?
□ Did I include headers for all types I used?
□ Did I avoid hallucinated includes (Engine.h, EngineMinimal.h)?
□ Did I use specific headers (Components/X.h, GameFramework/Y.h)?
□ Are forward declarations sufficient in .h, or do I need full includes?
□ Did I put the class's own header first in .cpp?
```

---

## Quick Reference: Common Mistakes

| Mistake | Symptom | Fix |
|---------|---------|-----|
| Updated only .cpp | Linker error: undefined reference | Update .h declaration |
| Updated only .h | Linker error: unresolved external | Update .cpp implementation |
| Missing include | "Incomplete type" or "undefined" | Add specific header include |
| Wrong include path | "No such file or directory" | Use correct UE5 path pattern |
| Monolithic include | Slow compilation | Use specific headers |
| Forward declaration in .cpp | None (but bad practice) | Use full include in .cpp |

---

## Summary: The Golden Rules

1. **Always read both `.h` and `.cpp` before modifying either**
2. **Always update both files when changing signatures**
3. **Include What You Use** - every type needs its header
4. **Use specific headers** - avoid monolithic includes
5. **Verify synchronization** - check both files after editing
6. **Own header first** - always `#include "MyClass.h"` first in `.cpp`
7. **Forward declare in headers** - include in source files

---

*This guide must be consulted before any Unreal C++ function modification or class creation.*
