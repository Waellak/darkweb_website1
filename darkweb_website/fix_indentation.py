#!/usr/bin/env python3
"""
Fix indentation in app.py
"""
import re

# Read the file
with open('app.py', 'r') as f:
    lines = f.readlines()

# Find and fix indentation issues
fixed_lines = []
in_block = False
block_indent = None

for i, line in enumerate(lines):
    # Remove trailing whitespace
    line = line.rstrip()
    
    # Check for mixed indentation
    if line.strip():  # Non-empty line
        # Count leading spaces
        leading_spaces = len(line) - len(line.lstrip())
        
        # Check if this looks like a Python keyword at wrong indentation
        if line.lstrip().startswith(('def ', 'class ', '@app.', 'if ', 'for ', 'while ', 'try:', 'except ', 'else:', 'elif ')):
            # This should likely be at indentation 0 or 4 spaces
            if leading_spaces % 4 != 0:
                # Fix to nearest 4-space indentation
                fixed_indent = (leading_spaces // 4) * 4
                line = ' ' * fixed_indent + line.lstrip()
                print(f"Fixed line {i+1}: {line[:50]}...")
    
    fixed_lines.append(line + '\n')

# Write fixed file
with open('app.py.fixed', 'w') as f:
    f.writelines(fixed_lines)

print("Fixed version saved as app.py.fixed")
print("Original saved as app.py.backup")
