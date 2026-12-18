import os
import sys
import threading
import time
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase, override_settings
from django.contrib.auth.models import User
from django.urls import reverse

from problems.judge_runtime import MAX_OUTPUT_BYTES, JUDGE_SLOTS, minimal_environment, run_bounded_process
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

    def test_timeout_kills_process_group(self):
        code = "import subprocess,sys,time; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)']); time.sleep(30)"
        returncode, stdout, stderr, timed_out = run_bounded_process(
            [sys.executable, '-I', '-S', '-c', code],
            timeout=0.2,
            cwd=os.getcwd(),
        )
        self.assertTrue(timed_out)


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
