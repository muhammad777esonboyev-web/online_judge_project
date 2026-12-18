import multiprocessing
import os
import sys
import tempfile
import threading
import time
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, override_settings
from django.contrib.auth.models import User
from django.urls import reverse

from problems.judge_runtime import MAX_OUTPUT_BYTES, JUDGE_SLOTS, minimal_environment, run_bounded_process
from problems.judge_slot_worker import hold_judge_slot
from problems.models import Problem, Submission


class BoundedProcessTests(SimpleTestCase):
    def test_stdout_and_stderr_are_capped(self):
        code = "import sys; sys.stdout.write('o' * 100000); sys.stderr.write('e' * 100000)"
        returncode, stdout, stderr, timed_out = run_bounded_process(
            [sys.executable, '-I', '-S', '-c', code],
            timeout=5,
            cwd=os.getcwd(),
        )
        self.assertEqual(returncode, 0)
        self.assertFalse(timed_out)
        self.assertEqual(len(stdout.encode('utf-8')), MAX_OUTPUT_BYTES)
        self.assertEqual(len(stderr.encode('utf-8')), MAX_OUTPUT_BYTES)

    def test_environment_omits_application_secrets(self):
        with patch.dict(os.environ, {'SECRET_KEY': 'secret-value', 'DATABASE_URL': 'sqlite:///secret.db', 'PATH': os.environ.get('PATH', '')}):
            env = minimal_environment()
        self.assertNotIn('SECRET_KEY', env)
        self.assertNotIn('DATABASE_URL', env)
        self.assertIn('PATH', env)
        self.assertEqual(env['PYTHONPATH'], '')

        supplied_env = {'SECRET_KEY': 'caller-secret', 'PATH': os.environ.get('PATH', '')}
        returncode, stdout, _, timed_out = run_bounded_process(
            [sys.executable, '-I', '-S', '-c', "import os; print(os.getenv('SECRET_KEY', 'missing'))"],
            timeout=5,
            cwd=os.getcwd(),
            env=supplied_env,
        )
        self.assertEqual(returncode, 0)
        self.assertFalse(timed_out)
        self.assertEqual(stdout.strip(), 'missing')

    def test_timeout_stops_the_direct_child(self):
        code = 'import time; time.sleep(30)'
        returncode, stdout, stderr, timed_out = run_bounded_process(
            [sys.executable, '-I', '-S', '-c', code],
            timeout=0.2,
            cwd=os.getcwd(),
        )
        self.assertTrue(timed_out)

    def test_parallel_judge_slots_are_limited_to_two_threads(self):
        state = {'active': 0, 'peak': 0}
        state_lock = threading.Lock()

        def occupy_slot():
            with JUDGE_SLOTS:
                with state_lock:
                    state['active'] += 1
                    state['peak'] = max(state['peak'], state['active'])
                time.sleep(0.08)
                with state_lock:
                    state['active'] -= 1

        threads = [threading.Thread(target=occupy_slot) for _ in range(4)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=3)
        self.assertTrue(all(not thread.is_alive() for thread in threads))
        self.assertLessEqual(state['peak'], 2)

    def test_parallel_judge_slots_are_limited_across_processes(self):
        context = multiprocessing.get_context('spawn')
        events = context.Queue()
        processes = [context.Process(target=hold_judge_slot, args=(events,)) for _ in range(4)]
        for process in processes:
            process.start()

        active = 0
        peak = 0
        for _ in range(len(processes) * 2):
            event = events.get(timeout=10)
            if event == 'start':
                active += 1
                peak = max(peak, active)
            else:
                active -= 1
        for process in processes:
            process.join(timeout=5)

        self.assertTrue(all(process.exitcode == 0 for process in processes))
        self.assertLessEqual(peak, 2)

    def test_timeout_kills_process_group(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            marker = os.path.join(temp_dir, 'child-finished')
            child_code = f"import time; time.sleep(0.8); open({marker!r}, 'w').close()"
            code = (
                "import subprocess,sys,time; "
                f"subprocess.Popen([sys.executable, '-I', '-S', '-c', {child_code!r}], "
                "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); "
                "time.sleep(30)"
            )
            _, _, _, timed_out = run_bounded_process(
                [sys.executable, '-I', '-S', '-c', code],
                timeout=0.2,
                cwd=temp_dir,
            )
            self.assertTrue(timed_out)
            time.sleep(1)
            self.assertFalse(os.path.exists(marker), 'the timed-out child process survived')


class JudgeDisabledTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='judge-disabled-user', password='pass123')
        self.problem = Problem.objects.create(title='Disabled', description='test', time_limit=1000, memory_limit=64)

    @override_settings(JUDGE_ENABLED=False)
    def test_submission_is_not_created_or_executed_when_disabled(self):
        self.client.force_login(self.user)
        with patch('problems.views.run_code') as run_code:
            response = self.client.post(reverse('problem_detail', args=[self.problem.pk]), {'code': 'print(1)', 'language': 'python'})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(Submission.objects.count(), 0)
        run_code.assert_not_called()

    @override_settings(JUDGE_ENABLED=False)
    def test_submit_control_is_not_rendered_when_disabled(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('problem_detail', args=[self.problem.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kod yuborish vaqtincha o‘chirilgan')
        self.assertNotContains(response, 'Yechishni tekshirish')
