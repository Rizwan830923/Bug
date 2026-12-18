# Common Python Errors

These notes help beginners recognize common Python exceptions. Examples are
illustrative; BUG HUNTER reviews code as text and does not execute it.

## SyntaxError

Python cannot parse the source, often because of a missing colon, quote, or
parenthesis. Check the reported line and the line just before it.

## NameError

The code uses a name Python cannot find. Check spelling, capitalization, and
whether the name is defined in the current scope.

## TypeError

An operation or function call does not support the supplied type or arguments.
Check the values' types and the function's expected parameters.

## ValueError

The value has the right general type but is not valid for the operation. For
example, converting the text `"hello"` to an integer raises `ValueError`.

## IndexError

A sequence index is outside the available positions. Remember that indexes
start at zero, and check whether the sequence is empty before accessing it.

## KeyError

A dictionary does not contain the requested key. Check the key's spelling or
whether the key is optional before looking it up.

## ZeroDivisionError

A division uses zero as its denominator. Check that the denominator can be
nonzero before relying on the division.

## AttributeError

An object does not have the requested attribute or method. Check the object's
actual type, the attribute's spelling, and whether the value is `None`.

## ModuleNotFoundError

Python cannot find an imported module. Check the module name and the Python
environment in which the project is configured.

## Further reading

- [Built-in exceptions](https://docs.python.org/3/library/exceptions.html)
- [Errors and exceptions tutorial](https://docs.python.org/3/tutorial/errors.html)
