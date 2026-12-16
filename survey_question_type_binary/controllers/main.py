# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo.addons.survey.controllers.main import Survey


class SurveyBinary(Survey):
    def _get_access_data(self, *args, **kwargs):
        # The validators only receive the submitted values: carry the attempt
        # they belong to, now that its tokens have been checked, so that a
        # mandatory binary question already answered by a previous pass is not
        # reported as missing when the page is submitted again without a new
        # file (the form hides the input once a file is stored).
        access_data = dict(super()._get_access_data(*args, **kwargs))
        answer_sudo = access_data["answer_sudo"]
        if access_data["validity_code"] is True and answer_sudo:
            survey_context = {"survey_binary_user_input_id": answer_sudo.id}
            access_data["survey_sudo"] = access_data["survey_sudo"].with_context(
                **survey_context
            )
            access_data["answer_sudo"] = answer_sudo.with_context(**survey_context)
        return access_data
