from django.test import TestCase

from problems.judge import run_code


class SecureCodeExecutionTests(TestCase):
    def test_python_code_with_system_call_is_blocked(self):
        result, output, _, _ = run_code('python', "import os; os.system('echo HACKED')", '', 1000)

        self.assertEqual(result, 'Xavfsizlik xatosi')
        self.assertIn('subprocess', output.lower())

    def test_cpp_code_with_system_call_is_blocked(self):
        code = '''
#include <cstdlib>
int main() {
    system("echo HACKED");
    return 0;
}
'''

        result, output, _, _ = run_code('cpp', code, '', 1000)

        self.assertEqual(result, 'Xavfsizlik xatosi')
        self.assertIn('system', output.lower())
