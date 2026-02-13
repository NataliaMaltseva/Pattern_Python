import abc
import smtplib

DEFAULT_HOST = 'localhost'
DEFAULT_PORT = '127'


class AbstractNotifications(abc.ABC):
    """
        Абстрактный класс уведомлений
    """
    @abc.abstractmethod
    def send(self, destination, message):
        raise NotImplemented

class EmailNotifications(AbstractNotifications):
    def __init__(self, smtp_host = DEFAULT_HOST, port = DEFAULT_PORT):
        self.server = smtplib.SMTP(smtp_host, port = port)
        self.server.noop()
    
    def send(self, destination, message):
        msg = f'Subject: allocation service notification \n {message}'
        self.server.sendmail(
            from_addr='allocations@example.com',
            to_addrs=[destination],
            msg=msg
        )
