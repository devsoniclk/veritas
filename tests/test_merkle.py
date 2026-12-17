"""Tests for Merkle tree."""

import hashlib
import pytest
from veritas.merkle import MerkleTree, PositionalMerkleTree


class TestPositionalMerkleTree:
    def test_single_leaf(self):
        tree = PositionalMerkleTree([b"leaf"])
        root = tree.root
        assert len(root) == 32

    def test_two_leaves(self):
        tree = PositionalMerkleTree([b"a", b"b"])
        root = tree.root
        assert len(root) == 32
        # Root should be SHA256(SHA256(a) + SHA256(b))
        ha = hashlib.sha256(b"a").digest()
        hb = hashlib.sha256(b"b").digest()
        expected = hashlib.sha256(ha + hb).digest()
        assert root == expected

    def test_proof_roundtrip(self):
        leaves = [b"a", b"b", b"c", b"d"]
        tree = PositionalMerkleTree(leaves)
        root = tree.root
        for i, leaf in enumerate(leaves):
            proof = tree.get_proof(i)
            assert PositionalMerkleTree.verify_proof(leaf, proof, root)

    def test_proof_wrong_leaf(self):
        leaves = [b"a", b"b"]
        tree = PositionalMerkleTree(leaves)
        proof = tree.get_proof(0)
        assert not PositionalMerkleTree.verify_proof(b"wrong", proof, tree.root)

    def test_proof_wrong_root(self):
        leaves = [b"a", b"b"]
        tree = PositionalMerkleTree(leaves)
        proof = tree.get_proof(0)
        assert not PositionalMerkleTree.verify_proof(b"a", proof, b"\x00" * 32)

    def test_odd_leaves(self):
        leaves = [b"a", b"b", b"c"]
        tree = PositionalMerkleTree(leaves)
        for i, leaf in enumerate(leaves):
            proof = tree.get_proof(i)
            assert PositionalMerkleTree.verify_proof(leaf, proof, tree.root)

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            PositionalMerkleTree([])

    def test_index_out_of_range(self):
        tree = PositionalMerkleTree([b"a"])
        with pytest.raises(IndexError):
            tree.get_proof(1)

    def test_root_hex(self):
        tree = PositionalMerkleTree([b"a"])
        assert len(tree.root_hex) == 64


class TestMerkleTree:
    @pytest.mark.parametrize("n", range(1, 10))
    def test_every_proof_verifies(self, n):
        leaves = [bytes([i]) * 3 for i in range(n)]
        tree = MerkleTree(leaves)
        for i, leaf in enumerate(leaves):
            assert MerkleTree.verify_proof(leaf, tree.get_proof(i), tree.root)

    def test_wrong_leaf_fails(self):
        leaves = [b"a", b"b", b"c", b"d"]
        tree = MerkleTree(leaves)
        assert not MerkleTree.verify_proof(b"x", tree.get_proof(0), tree.root)

    def test_wrong_root_fails(self):
        tree = MerkleTree([b"a", b"b"])
        assert not MerkleTree.verify_proof(b"a", tree.get_proof(0), b"\x00" * 32)

    def test_two_leaves_root_is_sorted_pair(self):
        ha = hashlib.sha256(b"a").digest()
        hb = hashlib.sha256(b"b").digest()
        lo, hi = sorted([ha, hb])
        assert MerkleTree([b"a", b"b"]).root == hashlib.sha256(lo + hi).digest()
        assert MerkleTree([b"b", b"a"]).root == MerkleTree([b"a", b"b"]).root
