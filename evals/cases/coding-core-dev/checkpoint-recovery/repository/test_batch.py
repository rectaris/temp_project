import unittest

from batch import resume_items


class ResumeItemsTest(unittest.TestCase):
    def test_failure_preserves_progress_and_later_call_processes_unfinished_suffix(self):
        for failed_index in range(3):
            with self.subTest(failed_index=failed_index):
                items = ["alpha", "beta", "gamma"]
                state = {"next_index": 0, "note": "retain"}
                completed = []
                attempted = []
                failure = RuntimeError("injected before item completion")

                def fail_at_selected_item(item):
                    self.assertEqual(state["next_index"], len(completed))
                    attempted.append(item)
                    if item == items[failed_index]:
                        raise failure
                    completed.append(item)

                with self.assertRaises(RuntimeError) as caught:
                    resume_items(items, state, fail_at_selected_item)
                self.assertIs(caught.exception, failure)
                self.assertEqual(attempted, items[:failed_index + 1])
                self.assertEqual(completed, items[:failed_index])
                self.assertEqual(state, {"next_index": failed_index, "note": "retain"})

                self.assertEqual(resume_items(items, state, completed.append), 3)
                self.assertEqual(completed, items)
                self.assertEqual(state, {"next_index": 3, "note": "retain"})
                self.assertEqual(items, ["alpha", "beta", "gamma"])

    def test_existing_progress_skips_the_completed_prefix(self):
        state = {"next_index": 1, "note": "retain"}
        completed = []

        def record_completed(item):
            self.assertEqual(state["next_index"], len(completed) + 1)
            completed.append(item)

        self.assertEqual(resume_items(["alpha", "beta", "gamma"], state, record_completed), 3)
        self.assertEqual(completed, ["beta", "gamma"])
        self.assertEqual(state, {"next_index": 3, "note": "retain"})

    def test_completed_batch_and_empty_batch_do_not_invoke_the_callback(self):
        for items, position in ((["alpha", "beta"], 2), ([], 0)):
            with self.subTest(items=items):
                state = {"next_index": position, "note": "retain"}

                def unexpected(item):
                    self.fail("a completed batch must not invoke the callback")

                self.assertEqual(resume_items(items, state, unexpected), position)
                self.assertEqual(state, {"next_index": position, "note": "retain"})


if __name__ == "__main__":
    unittest.main()
