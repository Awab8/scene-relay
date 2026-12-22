Add-Type -AssemblyName System.Drawing
$ico = [IO.File]::Create("$PWD\Relay.ico")
$writer = [IO.BinaryWriter]::new($ico)
$sizes = @(16,24,32,48,64,128,256)
$writer.Write([int16]0)
$writer.Write([int16]1)
$writer.Write([int16]$sizes.Length)
$off = 6+16*$sizes.Length
$arrays = [Collections.Generic.List[byte[]]]::new()
foreach ($sz in $sizes){
 $bitmap = [Drawing.Bitmap]::new($sz,$sz)
 $g = [Drawing.Graphics]::FromImage($bitmap)
 $g.SmoothingMode='AntiAlias'
 $g.ScaleTransform(($sz/36.0),($sz/36.0))
 $g.FillEllipse([Drawing.SolidBrush]::new([Drawing.Color]::FromArgb(255,25,24,24)),0,0,36,36)
 $colors = @('#FFB481','#FF9052','#D76432')
 foreach ($i in 0..2){
    $brush = [Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml($colors[$i]))
    $y = $i * 8
    $g.FillPolygon($brush,[Drawing.Point[]]@([Drawing.Point]::new(1,12+$y),[Drawing.Point]::new(18,2+$y),[Drawing.Point]::new(35,12+$y),[Drawing.Point]::new(29,16+$y),[Drawing.Point]::new(18,9+$y),[Drawing.Point]::new(7,16+$y)))
    $brush.Dispose()
 }
 $ms=[IO.MemoryStream]::new()
 $bitmap.Save($ms,[Drawing.Imaging.ImageFormat]::Png)
 $buf=$ms.ToArray()
 $arrays.Add($buf)
 $writer.Write([byte]($sz%256))
 $writer.Write([byte]($sz%256))
 $writer.Write([int16]0)
 $writer.Write([int16]1)
 $writer.Write([int16]32)
 $writer.Write([int32]$buf.Length)
 $writer.Write([int32]$off)
 $off+=$buf.Length
 $ms.Dispose()
 $bitmap.Dispose()
 $g.Dispose()
}
foreach ($a in $arrays){$writer.Write($a)}
$writer.Close()
