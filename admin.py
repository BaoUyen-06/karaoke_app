import dao
from flask import abort, redirect, request,Response
from flask_admin import Admin, AdminIndexView, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from flask_login import current_user, logout_user
from db import app, db
from model import DichVu, HoaDon, UserRoles
import csv
import io

class MyAdminIndexView(AdminIndexView):

    @expose("/")
    def index(self):
        return self.render("admin/index.html")
   


class DichVuView(ModelView):
    column_list = ["MADV", "TENDV", "LOAIDV", "GIA", "TONKHO"]
    column_searchable_list = ["TENDV", "LOAIDV"]
    column_filters = ["LOAIDV", "GIA"]
    def is_accessible(self)->bool:
        return current_user.is_authenticated and current_user.role in [UserRoles.STAFF, UserRoles.OWNER]
    def inaccessible_callback(self,name,**kwargs):
        return redirect("/admin")


'''class MyStatView(BaseView):

    @expose("/")
    def index(self):
        return self.render("admin/stats.html")
    def is_accessible(self)->bool:
        return current_user.is_authenticated and current_user.role == 'OWNER'
        '''

class MyStatView(BaseView):
    @expose('/')
    def index(self):
        if not current_user.is_authenticated or current_user.role != UserRoles.OWNER:
            return redirect('/')

        mode = request.args.get('mode', 'day')
        stats_data = dao.stats_revenue_by_week() if mode == 'week' else dao.stats_revenue_by_day()
        hourly_trend = dao.stats_usage_trend_by_hour()

        return self.render(
            'admin/stats.html',
            mode=mode,
            stats_data=stats_data,
            hourly_trend=hourly_trend
        )

    @expose('/export')
    def export(self):
        if not current_user.is_authenticated or current_user.role != UserRoles.OWNER:
            return redirect('/')

        mode = request.args.get('mode', 'day')
        rows = dao.stats_revenue_by_week() if mode == 'week' else dao.stats_revenue_by_day()

        if not rows:
            return "<script>alert('Không có dữ liệu báo cáo trong khoảng thời gian này'); history.back();</script>"

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Tuần' if mode == 'week' else 'Ngày', 'Số lượt', 'Tiền giờ', 'Tiền dịch vụ', 'Tổng doanh thu'])

        for r in rows:
            col1 = f"Tuần {r.tuan}/{r.nam}" if mode == 'week' else (r.ngay.strftime('%d/%m/%Y') if hasattr(r.ngay, 'strftime') else str(r.ngay))
            writer.writerow([col1, r.so_luot, r.tien_gio or 0, r.tien_dv or 0, r.tong_doanh_thu or 0])

        filename = 'bao_cao_tuan.csv' if mode == 'week' else 'bao_cao_ngay.csv'
        return Response(
            output.getvalue().encode('utf-8-sig'),
            mimetype='text/csv',
            headers={'Content-Disposition': f'attachment; filename={filename}'}
        )


class MyLogoutView(BaseView):
    @expose("/")
    def index(self):
        logout_user()
        return redirect("/admin")
    def is_accessible(self) -> bool:
        return current_user.is_authenticated

# Khởi tạo Admin
admin = Admin(
    app=app,
    name="Karaoke Room Booking",
    url="/admin",  # Đường dẫn admin
    index_view=MyAdminIndexView(),
    
)

admin.add_view(DichVuView(DichVu, db.session, name="Food and drink"))
admin.add_view(MyStatView(name="Analystic"))
admin.add_view(MyLogoutView(name="Đăng xuất"))