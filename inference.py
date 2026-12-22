"""Minimal ONNX adapter for the local CPU and optional Windows DirectML."""
import os
from pathlib import Path
import sys
import hashlib
import numpy as np
import cv2

LIB=Path(__file__).resolve().parent / '.ort'
if sys.prefix == sys.base_prefix and LIB.is_dir():
    sys.path.insert(0,str(LIB))


class Engine:
    def __init__(self, path, digest, backend=None):
        self.data=Path(path).read_bytes()
        if hashlib.sha256(self.data).hexdigest()!=digest:
            raise ValueError(f'模型校验失败，请检查 {Path(path).name}')
        self.backend=backend or os.environ.get('COURT_BACKEND','auto')
        self.session=None
        self.checked=False
        self.net=None
        self.name='opencv'
        if self.backend!='opencv':
            try:
                import onnxruntime as ort
                opts=ort.SessionOptions()
                opts.intra_op_num_threads=4
                opts.enable_mem_pattern=False
                opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
                opts.log_severity_level=3
                providers=['CPUExecutionProvider']
                if self.backend!='cpu' and 'DmlExecutionProvider' in ort.get_available_providers():
                    opts.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
                    index=int(os.getenv('COURT_DML_ID','0'))
                    providers.insert(0,('DmlExecutionProvider',{'device_id':str(index)}))
                sess=ort.InferenceSession(self.data,sess_options=opts,providers=providers)
                self.input=sess.get_inputs()[0].name
                self.name='dml:'+str(index) if sess.get_providers()[0]=='DmlExecutionProvider' else 'ort-cpu'
                self.session=sess
            except Exception as exc:
                print('ONNX Runtime 不可用，改用 OpenCV：',exc,flush=True)
        if self.session is None:
            self._opencv()

    def _opencv(self):
        self.session=None
        self.name='opencv'
        self.net=cv2.dnn.readNetFromONNX(np.frombuffer(self.data, np.uint8))

    def __call__(self, blob):
        if self.session is not None:
            try:
                out=self.session.run(None,{self.input:blob})[0]
                if self.name.startswith('dml') and not self.checked:
                    import onnxruntime as ort
                    opts=ort.SessionOptions()
                    opts.intra_op_num_threads=4
                    cpu=ort.InferenceSession(self.data,sess_options=opts,providers=['CPUExecutionProvider'])
                    target=cpu.run(None,{self.input:blob})[0]
                    # Compare both the encoded boxes and all class probabilities.
                    if not np.allclose(target,out,rtol=.003,atol=.002):
                        print('DirectML 首帧与 CPU 不一致，本次使用 CPU',flush=True)
                        self.session,self.name=cpu,'ort-cpu'
                        out=target
                    self.checked=True
                return out
            except Exception as exc:
                if self.name.startswith('dml'):
                    print('DirectML 运行异常，切换 CPU',str(exc)[:150],flush=True)
                    self.session.set_providers(['CPUExecutionProvider'])
                    self.name='ort-cpu'
                    return self.session.run(None,{self.input:blob})[0]
                raise
        self.net.setInput(blob)
        return self.net.forward()
