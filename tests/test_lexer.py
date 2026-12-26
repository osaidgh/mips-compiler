
import unittest

from lexer import Lexer, LexerError, Token, tokenize


class TestLexer(unittest.TestCase):

    def types(self, source):
        return [
            token.type
            for token in Lexer(source).tokenize()
        ]

    def test_variable_declaration(self):
        self.assertEqual(
            tokenize("int x = 5;"),
            [
                Token("INT", "int", 1, 1),
                Token("ID", "x", 1, 5),
                Token("=", "=", 1, 7),
                Token("NUMBER", 5, 1, 9),
                Token(";", ";", 1, 10),
                Token("EOF", None, 1, 11),
            ],
        )

    def test_keywords_and_identifiers(self):
        self.assertEqual(
            self.types(
                "int void if else while for "
                "return print integer _x x2"
            ),
            [
                "INT", "VOID", "IF", "ELSE",
                "WHILE", "FOR", "RETURN", "PRINT",
                "ID", "ID", "ID", "EOF"
            ],
        )

    def test_arithmetic(self):
        self.assertEqual(
            self.types("x=-2+3*(4-1);"),
            [
                "ID", "=", "-", "NUMBER", "+",
                "NUMBER", "*", "(", "NUMBER",
                "-", "NUMBER", ")", ";", "EOF"
            ],
        )

    def test_comparisons(self):
        self.assertEqual(
            self.types("== != < > <= >= ="),
            ["==", "!=", "<", ">", "<=", ">=", "=", "EOF"],
        )

    def test_update_and_logical_operators(self):
        self.assertEqual(
            self.types("i++; j--; !a && b || c != d;"),
            [
                "ID", "++", ";", "ID", "--", ";", "!", "ID",
                "&&", "ID", "||", "ID", "!=", "ID", ";", "EOF",
            ],
        )

    def test_division_and_remainder_next_to_comments(self):
        self.assertEqual(
            self.types("12/* block */ / 3 // line\n% 2"),
            ["NUMBER", "/", "NUMBER", "%", "NUMBER", "EOF"],
        )

    def test_single_ampersand_and_pipe_are_invalid(self):
        for symbol in ("&", "|"):
            with self.subTest(symbol=symbol), self.assertRaises(LexerError):
                tokenize(symbol)

    def test_arrays_and_ternary(self):
        self.assertEqual(
            self.types("a[0]=x>0?1:2;"),
            [
                "ID", "[", "NUMBER", "]", "=",
                "ID", ">", "NUMBER", "?",
                "NUMBER", ":", "NUMBER", ";", "EOF"
            ],
        )

    def test_function_and_control_flow(self):
        self.assertEqual(
            self.types(
                "int f(int x,int y)"
                "{if(x<y)return x;else return y;}"
            ),
            [
                "INT", "ID", "(", "INT", "ID", ",",
                "INT", "ID", ")", "{",
                "IF", "(", "ID", "<", "ID", ")",
                "RETURN", "ID", ";", "ELSE",
                "RETURN", "ID", ";", "}", "EOF"
            ],
        )

    def test_comments(self):
        self.assertEqual(
            tokenize("// comment\n/* a\nb */int"),
            [
                Token("INT", "int", 3, 5),
                Token("EOF", None, 3, 8),
            ],
        )

    def test_line_and_column(self):
        self.assertEqual(
            tokenize("\r\n  print(x);\n")[0],
            Token("PRINT", "print", 2, 3),
        )

    def test_invalid_character(self):
        with self.assertRaisesRegex(
            LexerError, r"line 2, column 1"
        ):
            tokenize("int x;\n@")

    def test_unterminated_comment(self):
        with self.assertRaisesRegex(
            LexerError, r"line 2, column 2"
        ):
            tokenize("int x;\n /* comment")

    def test_empty_source(self):
        self.assertEqual(
            tokenize(""),
            [Token("EOF", None, 1, 1)],
        )


if __name__ == "__main__":
    unittest.main()
