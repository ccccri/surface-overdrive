"""tools/dev/oc_job.py: the supervisor must end jobs that finish, fail, hang or run too long, and notice a dead supervisor."""
import importlib.util
import os
import shutil
import tempfile
import time
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def load_module(base):
    os.environ["OC_JOBS_DIR"] = base
    spec = importlib.util.spec_from_file_location("oc_job", os.path.join(ROOT, "tools", "dev", "oc_job.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Supervisor(unittest.TestCase):
    def setUp(self):
        self.base = tempfile.mkdtemp()
        self.oc = load_module(self.base)

    def tearDown(self):
        shutil.rmtree(self.base, ignore_errors=True)

    def run_cmd(self, shell, timeout=30, stall=30):
        job_id = "t-" + str(len(os.listdir(self.base)))
        os.makedirs(self.oc.jdir(job_id))
        self.oc.save(dict(id=job_id, model="fake", prompt="p", cwd=self.base, state="starting", started=time.time(),
                          timeout=timeout, stall=stall, supervisor=0, pid=0, last_output=time.time(), bytes=0))
        self.oc.supervise(job_id, ["bash", "-c", shell], self.base, timeout, stall)
        return self.oc.load(job_id)

    def test_success(self):
        job = self.run_cmd("echo hello")
        self.assertEqual((job["state"], job["exit"]), ("done", 0))
        self.assertIn("hello", self.oc.tail_text(job["id"]))

    def test_failure(self):
        self.assertEqual(self.run_cmd("exit 3")["state"], "failed")

    def test_total_timeout_kills_the_whole_group(self):
        job = self.run_cmd("sleep 300 & echo x; wait", timeout=6, stall=100)
        self.assertEqual(job["state"], "timeout")
        self.assertFalse(self.oc.alive(job["pid"]))

    def test_silence_is_a_stall(self):
        job = self.run_cmd("echo start; sleep 300", timeout=100, stall=6)
        self.assertEqual(job["state"], "stalled")

    def test_output_keeps_a_job_alive(self):
        job = self.run_cmd("for i in 1 2 3 4; do echo $i; sleep 3; done", timeout=100, stall=7)
        self.assertEqual(job["state"], "done")

    def test_dead_supervisor_is_noticed(self):
        job = dict(id="j", model="m", prompt="p", cwd=".", state="running", started=1, timeout=1, stall=1, supervisor=2 ** 22 + 5, pid=0,
                   last_output=1, bytes=0)
        os.makedirs(self.oc.jdir("j"))
        self.oc.save(job)
        self.assertEqual(self.oc.refresh(self.oc.load("j"))["state"], "killed")


if __name__ == "__main__":
    unittest.main()
