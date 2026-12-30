# C Memory Management and Pointers

In C99, stack variables disappear when a function returns, while heap memory allocated
with malloc or calloc stays valid until free is called. Always check NULL after malloc
and track exact buffer sizes to avoid off-by-one writes and buffer overflows.

Valgrind and AddressSanitizer (-fsanitize=address) catch memory leaks and invalid reads
quickly during local testing on Linux.
