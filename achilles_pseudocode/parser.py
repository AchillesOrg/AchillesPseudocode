"""Recursive-descent parser for AchillesPseudocode (KA-Pseudo)."""

from __future__ import annotations

from .ast_nodes import (
    ArrayLiteral,
    AssignStmt,
    BinaryOp,
    BoolLiteral,
    BreakStmt,
    CallExpr,
    CallStmt,
    ContinueStmt,
    Expr,
    ExprStmt,
    ForStmt,
    FunctionDef,
    IfBranch,
    IfStmt,
    IndexExpr,
    InputStmt,
    NullLiteral,
    NumberLiteral,
    OutputStmt,
    Program,
    RepeatUntilStmt,
    ReturnStmt,
    Stmt,
    StringLiteral,
    UnaryOp,
    Variable,
    WhileStmt,
)
from .errors import ParseError
from .lexer import Token, TokenType, tokenize


class Parser:
    """Parses a stream of tokens into an AchillesPseudocode AST."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self.pos = 0

    def _peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def _match(self, *types: TokenType) -> Token | None:
        if self._peek().type in types:
            return self._advance()
        return None

    def _expect(self, tok_type: TokenType, message: str, hint: str | None = None) -> Token:
        tok = self._peek()
        if tok.type == tok_type:
            return self._advance()
        raise ParseError(message, line=tok.line, column=tok.column, hint=hint)

    def _skip_newlines(self) -> None:
        while self._peek().type == TokenType.NEWLINE:
            self._advance()

    def _expect_line_end(self) -> None:
        tok = self._peek()
        if tok.type in (TokenType.NEWLINE, TokenType.EOF):
            if tok.type == TokenType.NEWLINE:
                self._advance()
            return
        # Allow closing keywords immediately on same line if single-line block
        if tok.type in (
            TokenType.ELSE,
            TokenType.ELSEIF,
            TokenType.ENDIF,
            TokenType.ENDFOR,
            TokenType.ENDWHILE,
            TokenType.UNTIL,
            TokenType.ENDFUNCTION,
            TokenType.ENDPROCEDURE,
            TokenType.END,
        ):
            return
        raise ParseError(
            f"Unexpected token {tok.value!r} at end of statement.",
            line=tok.line,
            column=tok.column,
            hint="Put each statement on its own line, or check for missing operators.",
        )

    def _is_end_pair(self, second: TokenType) -> bool:
        return self._peek().type == TokenType.END and self._peek(1).type == second

    def parse(self) -> Program:
        self._skip_newlines()
        statements: list[Stmt] = []
        while self._peek().type != TokenType.EOF:
            statements.append(self._parse_statement())
            self._skip_newlines()
        return Program(line=1, statements=statements)

    def _parse_block(self, stop_types: set[TokenType], end_pair_type: TokenType | None = None) -> list[Stmt]:
        stmts: list[Stmt] = []
        self._skip_newlines()
        while self._peek().type != TokenType.EOF:
            if self._peek().type in stop_types:
                break
            if end_pair_type is not None and self._is_end_pair(end_pair_type):
                break
            stmts.append(self._parse_statement())
            self._skip_newlines()
        return stmts

    def _parse_statement(self) -> Stmt:
        tok = self._peek()

        if tok.type == TokenType.SET:
            return self._parse_set_stmt()
        if tok.type in (TokenType.OUTPUT, TokenType.DISPLAY, TokenType.PRINT):
            return self._parse_output_stmt()
        if tok.type in (TokenType.INPUT, TokenType.READ):
            return self._parse_input_stmt()
        if tok.type == TokenType.IF:
            return self._parse_if_stmt()
        if tok.type == TokenType.FOR:
            return self._parse_for_stmt()
        if tok.type == TokenType.WHILE:
            return self._parse_while_stmt()
        if tok.type == TokenType.REPEAT:
            return self._parse_repeat_stmt()
        if tok.type == TokenType.FUNCTION:
            return self._parse_function_def(is_procedure=False)
        if tok.type == TokenType.PROCEDURE:
            return self._parse_function_def(is_procedure=True)
        if tok.type == TokenType.CALL:
            return self._parse_call_stmt()
        if tok.type == TokenType.RETURN:
            return self._parse_return_stmt()
        if tok.type == TokenType.BREAK:
            self._advance()
            self._expect_line_end()
            return BreakStmt(line=tok.line)
        if tok.type == TokenType.CONTINUE:
            self._advance()
            self._expect_line_end()
            return ContinueStmt(line=tok.line)

        # Assignment (x <- expr or arr[i] <- expr) or Expression Statement
        expr = self._parse_expression()
        if self._match(TokenType.ASSIGN):
            if not isinstance(expr, (Variable, IndexExpr)):
                raise ParseError(
                    "Invalid assignment target.",
                    line=tok.line,
                    column=tok.column,
                    hint="You can only assign to a variable (e.g. x <- 10) or an array element (e.g. arr[0] <- 10).",
                )
            value = self._parse_expression()
            self._expect_line_end()
            return AssignStmt(line=tok.line, target=expr, value=value, style="arrow")

        self._expect_line_end()
        return ExprStmt(line=tok.line, expr=expr)

    def _parse_set_stmt(self) -> AssignStmt:
        set_tok = self._advance()  # SET
        target_tok = self._expect(
            TokenType.IDENT,
            "Expected variable name after SET.",
            hint="Example: SET score TO 100",
        )
        target: Variable | IndexExpr = Variable(line=target_tok.line, name=target_tok.value)
        while self._match(TokenType.LBRACKET):
            idx = self._parse_expression()
            self._expect(TokenType.RBRACKET, "Expected ']' after array index.")
            target = IndexExpr(line=target_tok.line, target=target, index=idx)

        self._expect(
            TokenType.TO,
            "Expected 'TO' after variable name in SET statement.",
            hint="Use 'SET x TO 10' or 'x <- 10'.",
        )
        value = self._parse_expression()
        self._expect_line_end()
        return AssignStmt(line=set_tok.line, target=target, value=value, style="set")

    def _parse_output_stmt(self) -> OutputStmt:
        kw_tok = self._advance()
        values: list[Expr] = [self._parse_expression()]
        while self._match(TokenType.COMMA):
            values.append(self._parse_expression())
        self._expect_line_end()
        return OutputStmt(line=kw_tok.line, values=values, keyword=kw_tok.value.upper())

    def _parse_input_stmt(self) -> InputStmt:
        kw_tok = self._advance()
        prompt: Expr | None = None
        if self._peek().type == TokenType.STRING:
            prompt = self._parse_expression()
            self._match(TokenType.COMMA)
        var_tok = self._expect(
            TokenType.IDENT,
            f"Expected variable name after {kw_tok.value.upper()}.",
            hint="Example: INPUT name",
        )
        self._expect_line_end()
        return InputStmt(line=kw_tok.line, variable=var_tok.value, prompt=prompt)

    def _parse_if_stmt(self) -> IfStmt:
        if_tok = self._advance()  # IF
        cond = self._parse_expression()
        self._expect(
            TokenType.THEN,
            "Expected 'THEN' after IF condition.",
            hint="Write: IF x > 5 THEN",
        )
        self._expect_line_end()

        stop = {TokenType.ELSE, TokenType.ELSEIF, TokenType.ENDIF}
        body = self._parse_block(stop, end_pair_type=TokenType.IF)
        branches = [IfBranch(condition=cond, body=body, line=if_tok.line)]
        else_body: list[Stmt] = []

        while True:
            if self._peek().type == TokenType.ELSEIF or (
                self._peek().type == TokenType.ELSE and self._peek(1).type == TokenType.IF
            ):
                branch_tok = self._advance()
                if branch_tok.type == TokenType.ELSE:
                    self._advance()  # consume IF
                elif_cond = self._parse_expression()
                self._expect(
                    TokenType.THEN,
                    "Expected 'THEN' after ELSE IF condition.",
                    hint="Write: ELSE IF x = 5 THEN",
                )
                self._expect_line_end()
                elif_body = self._parse_block(stop, end_pair_type=TokenType.IF)
                branches.append(IfBranch(condition=elif_cond, body=elif_body, line=branch_tok.line))
            elif self._peek().type == TokenType.ELSE:
                self._advance()
                self._expect_line_end()
                else_body = self._parse_block({TokenType.ENDIF}, end_pair_type=TokenType.IF)
                break
            else:
                break

        if self._match(TokenType.ENDIF):
            pass
        elif self._is_end_pair(TokenType.IF):
            self._advance()
            self._advance()
        else:
            tok = self._peek()
            raise ParseError(
                "Missing 'ENDIF' to close IF block.",
                line=tok.line,
                column=tok.column,
                hint=f"Close the IF started on line {if_tok.line} with ENDIF.",
            )

        self._expect_line_end()
        return IfStmt(line=if_tok.line, branches=branches, else_body=else_body)

    def _parse_for_stmt(self) -> ForStmt:
        for_tok = self._advance()  # FOR
        var_tok = self._expect(
            TokenType.IDENT,
            "Expected loop variable name after FOR.",
            hint="Example: FOR i <- 1 TO 10",
        )
        if not self._match(TokenType.ASSIGN, TokenType.EQ):
            tok = self._peek()
            raise ParseError(
                "Expected '<-' after FOR loop variable.",
                line=tok.line,
                column=tok.column,
                hint=f"Write: FOR {var_tok.value} <- 1 TO 10",
            )
        start = self._parse_expression()
        self._expect(
            TokenType.TO,
            "Expected 'TO' in FOR loop header.",
            hint=f"Write: FOR {var_tok.value} <- 1 TO 10",
        )
        end = self._parse_expression()

        step: Expr | None = None
        if self._match(TokenType.STEP):
            step = self._parse_expression()

        self._match(TokenType.DO)  # optional DO
        self._expect_line_end()

        body = self._parse_block({TokenType.ENDFOR}, end_pair_type=TokenType.FOR)
        if self._match(TokenType.ENDFOR):
            pass
        elif self._is_end_pair(TokenType.FOR):
            self._advance()
            self._advance()
        else:
            tok = self._peek()
            raise ParseError(
                "Missing 'ENDFOR' to close FOR loop.",
                line=tok.line,
                column=tok.column,
                hint=f"Close the FOR loop started on line {for_tok.line} with ENDFOR.",
            )

        self._expect_line_end()
        return ForStmt(line=for_tok.line, variable=var_tok.value, start=start, end=end, step=step, body=body)

    def _parse_while_stmt(self) -> WhileStmt:
        while_tok = self._advance()  # WHILE
        cond = self._parse_expression()
        self._match(TokenType.DO)  # optional or standard DO
        self._expect_line_end()

        body = self._parse_block({TokenType.ENDWHILE}, end_pair_type=TokenType.WHILE)
        if self._match(TokenType.ENDWHILE):
            pass
        elif self._is_end_pair(TokenType.WHILE):
            self._advance()
            self._advance()
        else:
            tok = self._peek()
            raise ParseError(
                "Missing 'ENDWHILE' to close WHILE loop.",
                line=tok.line,
                column=tok.column,
                hint=f"Close the WHILE loop started on line {while_tok.line} with ENDWHILE.",
            )

        self._expect_line_end()
        return WhileStmt(line=while_tok.line, condition=cond, body=body)

    def _parse_repeat_stmt(self) -> RepeatUntilStmt:
        rep_tok = self._advance()  # REPEAT
        self._expect_line_end()
        body = self._parse_block({TokenType.UNTIL})
        self._expect(
            TokenType.UNTIL,
            "Missing 'UNTIL <condition>' to close REPEAT loop.",
            hint=f"Close the REPEAT loop started on line {rep_tok.line} with UNTIL <condition>.",
        )
        cond = self._parse_expression()
        self._expect_line_end()
        return RepeatUntilStmt(line=rep_tok.line, body=body, condition=cond)

    def _parse_function_def(self, is_procedure: bool) -> FunctionDef:
        kw_tok = self._advance()  # FUNCTION or PROCEDURE
        kind = "PROCEDURE" if is_procedure else "FUNCTION"
        end_tok_type = TokenType.ENDPROCEDURE if is_procedure else TokenType.ENDFUNCTION
        pair_type = TokenType.PROCEDURE if is_procedure else TokenType.FUNCTION

        name_tok = self._expect(
            TokenType.IDENT,
            f"Expected name after {kind}.",
            hint=f"Example: {kind} my_algo(x, y)",
        )
        params: list[str] = []
        if self._match(TokenType.LPAREN):
            if self._peek().type != TokenType.RPAREN:
                params.append(
                    self._expect(TokenType.IDENT, "Expected parameter name.").value
                )
                while self._match(TokenType.COMMA):
                    params.append(
                        self._expect(TokenType.IDENT, "Expected parameter name after ','.").value
                    )
            self._expect(TokenType.RPAREN, f"Expected ')' after {kind.lower()} parameters.")
        self._expect_line_end()

        body = self._parse_block({end_tok_type}, end_pair_type=pair_type)
        if self._match(end_tok_type):
            pass
        elif self._is_end_pair(pair_type):
            self._advance()
            self._advance()
        else:
            tok = self._peek()
            raise ParseError(
                f"Missing 'END{kind}' to close {kind} '{name_tok.value}'.",
                line=tok.line,
                column=tok.column,
                hint=f"Close the {kind} started on line {kw_tok.line} with END{kind}.",
            )

        self._expect_line_end()
        return FunctionDef(
            line=kw_tok.line,
            name=name_tok.value,
            params=params,
            body=body,
            is_procedure=is_procedure,
        )

    def _parse_call_stmt(self) -> CallStmt:
        call_tok = self._advance()  # CALL
        name_tok = self._expect(
            TokenType.IDENT,
            "Expected procedure or function name after CALL.",
            hint="Example: CALL greet(\"Xavi\")",
        )
        args = self._parse_arg_list()
        self._expect_line_end()
        return CallStmt(line=call_tok.line, name=name_tok.value, args=args)

    def _parse_return_stmt(self) -> ReturnStmt:
        ret_tok = self._advance()  # RETURN
        value: Expr | None = None
        if self._peek().type not in (TokenType.NEWLINE, TokenType.EOF):
            value = self._parse_expression()
        self._expect_line_end()
        return ReturnStmt(line=ret_tok.line, value=value)

    def _parse_arg_list(self) -> list[Expr]:
        self._expect(TokenType.LPAREN, "Expected '(' for argument list.")
        args: list[Expr] = []
        if self._peek().type != TokenType.RPAREN:
            args.append(self._parse_expression())
            while self._match(TokenType.COMMA):
                args.append(self._parse_expression())
        self._expect(TokenType.RPAREN, "Expected ')' after arguments.")
        return args

    # --- Expressions (precedence climbing) ---

    def _parse_expression(self) -> Expr:
        return self._parse_or()

    def _parse_or(self) -> Expr:
        expr = self._parse_and()
        while tok := self._match(TokenType.OR):
            right = self._parse_and()
            expr = BinaryOp(line=tok.line, op="OR", left=expr, right=right)
        return expr

    def _parse_and(self) -> Expr:
        expr = self._parse_not()
        while tok := self._match(TokenType.AND):
            right = self._parse_not()
            expr = BinaryOp(line=tok.line, op="AND", left=expr, right=right)
        return expr

    def _parse_not(self) -> Expr:
        if tok := self._match(TokenType.NOT):
            operand = self._parse_not()
            return UnaryOp(line=tok.line, op="NOT", operand=operand)
        return self._parse_comparison()

    def _parse_comparison(self) -> Expr:
        expr = self._parse_additive()
        comp_map = {
            TokenType.EQ: "=",
            TokenType.NEQ: "<>",
            TokenType.LT: "<",
            TokenType.LTE: "<=",
            TokenType.GT: ">",
            TokenType.GTE: ">=",
        }
        while self._peek().type in comp_map:
            tok = self._advance()
            right = self._parse_additive()
            expr = BinaryOp(line=tok.line, op=comp_map[tok.type], left=expr, right=right)
        return expr

    def _parse_additive(self) -> Expr:
        expr = self._parse_multiplicative()
        while tok := self._match(TokenType.PLUS, TokenType.MINUS):
            op = "+" if tok.type == TokenType.PLUS else "-"
            right = self._parse_multiplicative()
            expr = BinaryOp(line=tok.line, op=op, left=expr, right=right)
        return expr

    def _parse_multiplicative(self) -> Expr:
        expr = self._parse_unary()
        op_map = {
            TokenType.STAR: "*",
            TokenType.SLASH: "/",
            TokenType.DIV: "DIV",
            TokenType.MOD: "MOD",
        }
        while self._peek().type in op_map:
            tok = self._advance()
            right = self._parse_unary()
            expr = BinaryOp(line=tok.line, op=op_map[tok.type], left=expr, right=right)
        return expr

    def _parse_unary(self) -> Expr:
        if tok := self._match(TokenType.MINUS, TokenType.PLUS):
            op = "-" if tok.type == TokenType.MINUS else "+"
            operand = self._parse_unary()
            return UnaryOp(line=tok.line, op=op, operand=operand)
        return self._parse_power()

    def _parse_power(self) -> Expr:
        expr = self._parse_postfix()
        if tok := self._match(TokenType.CARET):
            right = self._parse_unary()
            return BinaryOp(line=tok.line, op="^", left=expr, right=right)
        return expr

    def _parse_postfix(self) -> Expr:
        expr = self._parse_primary()
        while True:
            if self._peek().type == TokenType.LPAREN and isinstance(expr, Variable):
                args = self._parse_arg_list()
                expr = CallExpr(line=expr.line, name=expr.name, args=args)
            elif self._match(TokenType.LBRACKET):
                idx = self._parse_expression()
                self._expect(TokenType.RBRACKET, "Expected ']' after array index.")
                expr = IndexExpr(line=expr.line, target=expr, index=idx)
            else:
                break
        return expr

    def _parse_primary(self) -> Expr:
        tok = self._peek()

        if tok.type == TokenType.NUMBER:
            self._advance()
            val: int | float = float(tok.value) if "." in tok.value else int(tok.value)
            return NumberLiteral(line=tok.line, value=val)

        if tok.type == TokenType.STRING:
            self._advance()
            return StringLiteral(line=tok.line, value=tok.value)

        if tok.type == TokenType.TRUE:
            self._advance()
            return BoolLiteral(line=tok.line, value=True)

        if tok.type == TokenType.FALSE:
            self._advance()
            return BoolLiteral(line=tok.line, value=False)

        if tok.type == TokenType.NULL:
            self._advance()
            return NullLiteral(line=tok.line)

        if tok.type == TokenType.IDENT:
            self._advance()
            return Variable(line=tok.line, name=tok.value)

        if tok.type == TokenType.LBRACKET:
            self._advance()
            elements: list[Expr] = []
            if self._peek().type != TokenType.RBRACKET:
                elements.append(self._parse_expression())
                while self._match(TokenType.COMMA):
                    if self._peek().type == TokenType.RBRACKET:
                        break  # allow trailing comma
                    elements.append(self._parse_expression())
            self._expect(TokenType.RBRACKET, "Expected ']' to close array literal.")
            return ArrayLiteral(line=tok.line, elements=elements)

        if tok.type == TokenType.LPAREN:
            self._advance()
            expr = self._parse_expression()
            self._expect(TokenType.RPAREN, "Expected ')' to close parenthesized expression.")
            return expr

        raise ParseError(
            f"Unexpected token {tok.value!r} while parsing expression.",
            line=tok.line,
            column=tok.column,
            hint="Expected a number, string, variable, array, or parenthesized expression.",
        )


def parse_source(source: str) -> Program:
    """Lex and parse pseudocode source into a Program AST."""
    tokens = tokenize(source)
    return Parser(tokens).parse()
