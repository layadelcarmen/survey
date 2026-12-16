/** @odoo-module **/
/* global FileReader */
import {_t} from "@web/core/l10n/translation";
import publicWidget from "@web/legacy/js/public/public_widget";

publicWidget.registry.SurveyFormWidget.include({
    /**
     * Read the selected files before delegating to the standard submit
     * flow, so that validation, session handling and navigation stay those
     * of the survey module.
     */
    _submitForm(options) {
        // This._super is only bound during the synchronous call, while the
        // selected files are read asynchronously: keep a reference to it.
        const superSubmit = this._super.bind(this);
        return this._getSubmitBinaryValues().then((values) => {
            if (!values) {
                // A file exceeds the question limit: the errors are shown
                return;
            }
            this._binaryValues = values;
            return superSubmit(options);
        });
    },

    _prepareSubmitValues(formData, params) {
        const result = this._super(formData, params);
        Object.assign(params, this._binaryValues || {});
        return result;
    },

    /**
     * @returns {Promise<Object|false>} the selected files, by question id,
     *   encoded as expected by the server (base64 without the data URL
     *   prefix), or false when a file exceeds the question limit.
     */
    async _getSubmitBinaryValues() {
        const values = {};
        const errors = {};
        const inputs = this.el.querySelectorAll(
            "input[type=file][data-question-type='binary'], " +
                "input[type=file][data-question-type='multi_binary']"
        );
        await Promise.all(
            Array.from(inputs, (input) =>
                input.files.length
                    ? this._addSubmitBinaryValues(values, errors, input)
                    : null
            )
        );
        if (Object.keys(errors).length) {
            this._resetErrors();
            this._showErrors(errors);
            return false;
        }
        return values;
    },

    async _addSubmitBinaryValues(values, errors, input) {
        const maxFilesize = parseInt(input.dataset.maxFilesize || "0", 10);
        if (maxFilesize) {
            const oversized = Array.from(input.files).some(
                (file) => file.size > maxFilesize
            );
            if (oversized) {
                // Do not read or send a file the server would reject: only the
                // size is checked here, the mime type is sniffed on the server.
                errors[input.name] = _t(
                    "The file cannot exceed %(max_filesize)sMB in size.",
                    {max_filesize: maxFilesize / 1024 / 1024}
                );
                return;
            }
        }
        values[input.name] = await Promise.all(
            Array.from(input.files, async (file) => ({
                data: (await this._readFileAsDataURL(file)).split(",")[1],
                filename: file.name,
            }))
        );
    },

    _readFileAsDataURL(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (event) => resolve(event.target.result);
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
    },
});
