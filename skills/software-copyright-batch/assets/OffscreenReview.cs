// Compile with the isolated test harness only. No Window.Show, automation or input.
// Only use synthetic or approved, redacted content. Captures include visible text.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Threading;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;

namespace Scb.Review
{
    public static class OffscreenReview
    {
        private static string Plain(string value)
        {
            return (value ?? "").Replace('\t', ' ').Replace('\r', ' ').Replace('\n', ' ');
        }

        private static Rect Bounds(Visual visual, Visual root, Rect rect)
        {
            return visual == root ? rect : visual.TransformToAncestor(root).TransformBounds(rect);
        }

        private static string RectText(Rect r, double scale)
        {
            var x = (int)Math.Floor(r.Left * scale);
            var y = (int)Math.Floor(r.Top * scale);
            return String.Format(CultureInfo.InvariantCulture, "{0},{1},{2},{3}", x, y,
                Math.Ceiling(r.Right * scale) - x, Math.Ceiling(r.Bottom * scale) - y);
        }

        private static void Walk(DependencyObject item, FrameworkElement root,
                                 Rect viewport, double scale, StringBuilder log)
        {
            var node = item as UIElement;
            if (node != null) {
                if (node.Visibility != Visibility.Visible || node.Opacity <= 0) return;
                if (node is PasswordBox)
                    throw new InvalidOperationException("请在不含口令控件的隔离视图中采集。");
                Geometry clip = VisualTreeHelper.GetClip(node);
                if (clip != null) viewport.Intersect(Bounds(node, root, clip.Bounds));
                if (node.ClipToBounds || node is ScrollContentPresenter)
                    viewport.Intersect(Bounds(node, root, new Rect(node.RenderSize)));
                if (viewport.IsEmpty || viewport.Width <= 0 || viewport.Height <= 0) return;
            }
            var u = item as FrameworkElement;
            if (u != null && u.ActualWidth > 0 && u.ActualHeight > 0) {
                Rect full = Bounds(u, root, new Rect(u.RenderSize));
                Rect visible = Rect.Intersect(viewport, full);
                string id = AutomationProperties.GetAutomationId(u);
                // An accessibility description can differ from the visible caption.
                string text = "";
                string value = "";
                string kind = u.GetType().Name;
                if (u is ScrollContentPresenter) {
                    // A ListClip ID on the actual presenter is preferred. For an
                    // identified ScrollViewer expose just its content viewport too.
                    var owner = u.TemplatedParent as ScrollViewer;
                    if (String.IsNullOrEmpty(id) && owner != null) {
                        string ownerId = AutomationProperties.GetAutomationId(owner);
                        if (!String.IsNullOrEmpty(ownerId)) id = ownerId + ".viewport";
                    }
                    kind = "Pane";
                }
                if (u is TextBlock) {
                    kind = "Text";
                    text = ((TextBlock)u).Text;
                } else if (u is TextBox) {
                    kind = "Edit";
                    value = ((TextBox)u).Text;
                } else if (u is Button) {
                    kind = "Button";
                    text = ((Button)u).Content as string;
                } else if (u is ListViewItem || u is ListBoxItem) {
                    // Record row identity for queue diagnosis only. This role is
                    // explicitly excluded from native_index and transition readings.
                    kind = "ListItemName";
                    text = AutomationProperties.GetName(u);
                }
                if (!visible.IsEmpty && visible.Width > 0 && visible.Height > 0 &&
                    (!String.IsNullOrEmpty(id) || kind == "Text" || kind == "Button" ||
                     kind == "Edit" || u is ComboBox || u is CheckBox || u is ListBoxItem)) {
                    // Keep original item bounds; the viewport must not stretch
                    // to include clipped children or fake a smaller control.
                    log.Append(RectText(u is ScrollContentPresenter ? visible : full, scale))
                       .Append('\t').Append(Plain(kind)).Append('\t').Append(Plain(id))
                       .Append('\t').Append(Plain(text)).Append('\t').Append(Plain(value))
                       .Append('\t').AppendLine(u.IsEnabled ? "True" : "False");
                }
            }
            int count = VisualTreeHelper.GetChildrenCount(item);
            for (int i = 0; i < count; ++i)
                Walk(VisualTreeHelper.GetChild(item, i), root, viewport, scale, log);
        }

        // Path without extension, e.g. Path.Combine(auditFolder, "01-before").
        public static void Save(FrameworkElement root, int width, int height, int dpi, string stem)
        {
            if (root == null || root is Window || !root.CheckAccess() ||
                Thread.CurrentThread.GetApartmentState() != ApartmentState.STA ||
                PresentationSource.FromVisual(root) != null)
                throw new InvalidOperationException("仅接受在本 STA 线程创建、未连接桌面窗口的视图根。");
            if (width < 1 || height < 1 || width > 12000 || height > 12000 || dpi < 96 || dpi > 480)
                throw new ArgumentOutOfRangeException("width, height, dpi");
            double scale = dpi / 96.0;
            int w = (int)Math.Ceiling(width * scale), h = (int)Math.Ceiling(height * scale);
            if ((long)w * h > 40000000) throw new ArgumentException("请减小画布或输出比例。");
            string full = Path.GetFullPath(stem);
            if (full.StartsWith(@"\\", StringComparison.Ordinal) || !Directory.Exists(Path.GetDirectoryName(full)))
                throw new IOException("请使用已经创建的本地隔离目录。");
            string image = full + ".png", table = full + ".txt";
            if (File.Exists(image) || File.Exists(table)) throw new IOException("保留原记录，请使用新文件名。");
            var size = new Size(width, height);
            root.Measure(size);
            root.Arrange(new Rect(size));
            root.UpdateLayout();
            if (!root.IsMeasureValid || !root.IsArrangeValid || root.Visibility != Visibility.Visible ||
                root.Opacity <= 0 || root.ActualWidth <= 0 || root.ActualHeight <= 0)
                throw new InvalidOperationException("视图未就绪，请核对加载和绑定。");
            var sb = new StringBuilder();
            sb.AppendFormat(CultureInfo.InvariantCulture, "WPF offscreen | {0}x{1} | {2} dpi", w, h, dpi)
              .AppendLine().AppendLine("x,y,w,h\tType\tId\tText\tValue\tEnabled");
            Walk(root, root, new Rect(size), scale, sb);
            var frame = new RenderTargetBitmap(w, h, dpi, dpi, PixelFormats.Pbgra32);
            frame.Render(root);
            var png = new PngBitmapEncoder();
            png.Frames.Add(BitmapFrame.Create(frame));
            using (var output = File.Open(image, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                png.Save(output);
            using (var output = File.Open(table, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            using (var writer = new StreamWriter(output, new UTF8Encoding(false))) writer.Write(sb.ToString());
        }
    }
}
