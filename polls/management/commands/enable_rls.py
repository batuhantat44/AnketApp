from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = (
        "PostgreSQL'de tüm tablolarda Row Level Security'yi açar (politika eklemez). "
        "Supabase Data API'si (anon/authenticated roller) tablolara erişemez; Django'nun "
        "bağlandığı 'postgres' rolü RLS'i bypass ettiği için uygulama etkilenmez. "
        "migrate sonrası çalıştırın; tekrar çalıştırmak zararsızdır."
    )

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            self.stdout.write("PostgreSQL kullanılmıyor, RLS atlandı.")
            return
        quote = connection.ops.quote_name
        with connection.cursor() as cursor:
            tables = connection.introspection.table_names(cursor)
            for table in tables:
                cursor.execute(f"ALTER TABLE {quote(table)} ENABLE ROW LEVEL SECURITY")
        self.stdout.write(self.style.SUCCESS(f"{len(tables)} tabloda RLS etkinleştirildi."))
