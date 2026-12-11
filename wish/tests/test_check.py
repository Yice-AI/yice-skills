"""改写检查的守卫测试：真实翻过车的改写必须被拦下，合格的必须放行。不需要联网。"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check import problems  # noqa: E402


class CheckTest(unittest.TestCase):
    def assert_blocked(self, text, reason, original=""):
        self.assertTrue(any(reason in p for p in problems(text, original)), problems(text, original))

    def test_cliche(self):
        self.assert_blocked("假设明天一开干就会出最严重的事故，把仓库里每一件没做的事全揪出来。", "套话")

    def test_empty_premise(self):
        self.assert_blocked("假设这件事失败了，把原因全部找出来。", "假设得太空")

    def test_checklist(self):
        self.assert_blocked("把每一种路径（新人 / 老用户 / 企业版）全测一遍，标明年付、月付、升级、退款。", "在列举")

    def test_soft_goal(self):
        self.assert_blocked("证明它真的能做出更好的结果。", "软话")

    def test_weak_baseline(self):
        self.assert_blocked("做一期新视频，播放超过往期最好一期的 3 倍。", "往期")

    def test_outcome_needs_number(self):
        self.assert_blocked("拿最火的视频当对手，做一期不输它的。", "没有具体数字", "做一期能火的视频")

    def test_publish_needs_confirm(self):
        self.assert_blocked("做一期每个平台都破 10 万播放的视频。", "过目", "做一期新的发三个平台，要能火")

    def test_good_ones_pass(self):
        for text, original in [
            ("让这个快 100 倍", "这个有点慢"),
            ("先不做站。假设挑了你选的一个站，干满六个月，0 点击，现在就把仓库里每一件会导致这个结果的事全揪出来。",
             "我还没准备好做站，先把仓库扫一遍，看看还有什么没做"),
            ("把这篇演讲稿改到台下那个正低头回消息的人，听到第 30 秒就放下手机抬起头。", "这个稿子能打动人吗"),
        ]:
            self.assertEqual(problems(text, original), [], text)


if __name__ == "__main__":
    unittest.main()
