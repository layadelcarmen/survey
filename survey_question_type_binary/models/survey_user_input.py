# Copyright 2023 Jose Zambudio - Aures Tic <jose@aurestic.es>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import models
from odoo.exceptions import UserError
from odoo.fields import Command


class SurveyUserInput(models.Model):
    _inherit = "survey.user_input"

    def _save_lines(self, question, answer, comment=None, overwrite_existing=True):
        """Store the files uploaded on the submitted page.

        The answer holds the files of this submission, not the ones already
        stored: when a page is submitted again with new files the content of
        the existing line is replaced instead of the line itself, so that the
        ORM deletes the replaced files with their attachments and the line
        keeps its id. When the page is submitted again with no file (the
        input is hidden once a file is stored) the stored files are kept.

        :return: the line holding the files, the existing one when nothing was
            uploaded this time, the new one otherwise.
        """
        if question.question_type not in ("binary", "multi_binary"):
            return super()._save_lines(
                question, answer, comment=comment, overwrite_existing=overwrite_existing
            )
        old_answers = self.env["survey.user_input.line"].search(
            [
                ("user_input_id", "=", self.id),
                ("question_id", "=", question.id),
            ]
        )
        answers = answer if isinstance(answer, list | tuple) else [answer]
        answers = [binary for binary in answers if binary and binary.get("data")]
        if question.question_type == "binary" and len(answers) > 1:
            raise UserError(self.env._("Only one file can be uploaded per question."))
        if not answers and old_answers.answer_binary_ids:
            # nothing uploaded this time: keep the files of the previous pass,
            # nothing is overwritten
            return old_answers
        if old_answers and not overwrite_existing:
            raise UserError(self.env._("This answer cannot be overwritten."))
        vals = self._get_line_answer_values(question, answers, question.question_type)
        if old_answers:
            if "answer_binary_ids" in vals:
                vals["answer_binary_ids"] = [
                    Command.clear(),
                    *vals["answer_binary_ids"],
                ]
            # the respondent has no right on the files of the attempt: the
            # module replaces them on their behalf
            old_answers.sudo().write(vals)
            return old_answers
        return self.env["survey.user_input.line"].create(vals)

    def _get_line_answer_values(self, question, answer, answer_type):
        if answer_type not in ("binary", "multi_binary"):
            return super()._get_line_answer_values(question, answer, answer_type)
        answers = answer if isinstance(answer, list | tuple) else [answer]
        answers = [binary for binary in answers if binary]
        if not answers:
            # no file: let the parent create the skipped line
            return super()._get_line_answer_values(question, False, answer_type)
        return {
            "user_input_id": self.id,
            "question_id": question.id,
            "skipped": False,
            "answer_type": answer_type,
            "answer_binary_ids": [
                Command.create(
                    {
                        "value_binary": binary.get("data"),
                        "filename": binary.get("filename"),
                    }
                )
                for binary in answers
            ],
        }
