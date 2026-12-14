"""Паттерн «Состояние»: один класс на состояние выпускной работы."""


class ConditionError(Exception):
    """Не выполнено условие перехода (ответ 422)."""


def require(condition, message):
    if not condition:
        raise ConditionError(message)


def update_fields(thesis, data, *names):
    for name in names:
        value = getattr(data, name)
        if value is not None:
            setattr(thesis, name, value)


class ThesisState:
    code = ""
    actions = {}  # действие -> роль, которая его выполняет

    def handle(self, action, thesis, data):
        return getattr(self, action)(thesis, data)


class WithdrawMixin:
    def withdraw(self, thesis, data):
        return "withdrawn"


class Draft(WithdrawMixin, ThesisState):
    code = "draft"
    actions = {"submit": "student", "withdraw": "student"}

    def submit(self, thesis, data):
        update_fields(thesis, data, "title", "page_count", "originality")
        require(thesis.page_count >= 40, "Объём работы должен быть не меньше 40 страниц")
        return "on_supervisor_review"


class OnSupervisorReview(WithdrawMixin, ThesisState):
    code = "on_supervisor_review"
    actions = {"approve": "supervisor", "return_for_revision": "supervisor", "withdraw": "student"}

    def approve(self, thesis, data):
        require(thesis.originality >= 70, "Оригинальность текста должна быть не ниже 70 %")
        return "on_examination"

    def return_for_revision(self, thesis, data):
        return "revision"


class Revision(WithdrawMixin, ThesisState):
    code = "revision"
    actions = {"resubmit": "student", "withdraw": "student", "expire": "system"}

    def resubmit(self, thesis, data):
        update_fields(thesis, data, "title", "page_count", "originality")
        require(thesis.page_count >= 40, "Объём работы должен быть не меньше 40 страниц")
        return "on_supervisor_review"

    def expire(self, thesis, data):
        return "expired"


class OnExamination(ThesisState):
    code = "on_examination"
    actions = {
        "check_format": "norm_controller",
        "submit_review": "reviewer",
        "admit": "system",
        "reject": "system",
    }

    def check_format(self, thesis, data):
        require(thesis.norm_control_passed is None, "Нормоконтроль уже проведён")
        require(data.norm_control_passed is not None, "Укажите результат нормоконтроля norm_control_passed")
        thesis.norm_control_passed = data.norm_control_passed
        return self.code

    def submit_review(self, thesis, data):
        require(thesis.review_grade is None, "Рецензия уже получена")
        require(data.review_grade is not None, "Укажите оценку рецензента review_grade")
        thesis.review_grade = data.review_grade
        return self.code

    def admit(self, thesis, data):
        require(
            thesis.norm_control_passed is True and thesis.review_grade is not None and thesis.review_grade >= 3,
            "Для допуска нужны пройденный нормоконтроль и оценка рецензента не ниже 3",
        )
        return "admitted"

    def reject(self, thesis, data):
        require(
            thesis.norm_control_passed is not None and thesis.review_grade is not None,
            "Нормоконтроль и рецензирование ещё не завершены",
        )
        require(
            thesis.norm_control_passed is False or thesis.review_grade == 2,
            "Нормоконтроль пройден и оценка не ниже 3: работу нужно допустить",
        )
        return "not_admitted"


class Admitted(ThesisState):
    code = "admitted"


class NotAdmitted(ThesisState):
    code = "not_admitted"


class Expired(ThesisState):
    code = "expired"


class Withdrawn(ThesisState):
    code = "withdrawn"


STATES = {cls.code: cls for cls in (Draft, OnSupervisorReview, Revision, OnExamination,
                                    Admitted, NotAdmitted, Expired, Withdrawn)}

ROLE_ACTIONS = {(role, action) for cls in STATES.values() for action, role in cls.actions.items()}


def get_state(status):
    return STATES[status]()
